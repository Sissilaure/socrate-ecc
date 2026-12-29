"""Tests de l'ApiProvider sans clé ni réseau : les réponses de l'API sont simulées."""

import json

import httpx
import pytest

from contracts.provider import Provider
from gateway.api import ApiProvider
from gateway.generation import Generation, ProviderError

BASE_URL = "https://api.example.test/v1"


def completion(
    text="Que vaut total au premier tour ?",
    finish_reason="stop",
    prompt_tokens=120,
    completion_tokens=15,
    total_tokens=None,
):
    return {
        "model": "model-test",
        "choices": [
            {"message": {"role": "assistant", "content": text}, "finish_reason": finish_reason}
        ],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens or prompt_tokens + completion_tokens,
        },
    }


def make_provider(handler, sleeps=None, **kwargs):
    """Provider branché sur un faux serveur ; les attentes entre essais sont notées, pas faites."""
    client = httpx.Client(transport=httpx.MockTransport(handler))
    sleeps = sleeps if sleeps is not None else []
    return ApiProvider(client=client, sleep=sleeps.append, **kwargs)


def reply(body, status=200, headers=None):
    return lambda request: httpx.Response(status, json=body, headers=headers)


@pytest.fixture(autouse=True)
def api_config(monkeypatch):
    """Ni adresse ni modèle par défaut : les tests en fixent ; aucune variable réelle ne fuit."""
    for name in (
        "LLM_API_KEY",
        "LLM_API_MAX_TOKENS",
        "LLM_API_MAX_RETRIES",
        "LLM_API_TIMEOUT_S",
        "LLM_API_REASONING_EFFORT",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LLM_API_BASE_URL", BASE_URL)
    monkeypatch.setenv("LLM_API_MODEL", "model-test")


def test_respects_provider_contract():
    assert isinstance(make_provider(reply(completion())), Provider)


def test_generate_returns_text_tokens_and_latency():
    result = make_provider(reply(completion())).generate("Mon code ne marche pas")
    assert isinstance(result, Generation)
    assert result.text == "Que vaut total au premier tour ?"
    assert (result.tokens_in, result.tokens_out) == (120, 15)
    assert result.model == "model-test"
    assert result.latency_ms >= 0


def test_sends_openai_compatible_request():
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json=completion())

    make_provider(handler, api_key="cle-test").generate("le prompt")
    assert seen["url"] == f"{BASE_URL}/chat/completions"
    assert seen["auth"] == "Bearer cle-test"
    assert seen["body"]["model"] == "model-test"
    assert seen["body"]["messages"] == [{"role": "user", "content": "le prompt"}]
    assert seen["body"]["max_tokens"] == 2000
    assert "reasoning_effort" not in seen["body"]


def test_settings_come_from_environment(monkeypatch):
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json=completion())

    monkeypatch.setenv("LLM_API_BASE_URL", "https://autre.test/openai/")
    monkeypatch.setenv("LLM_API_MODEL", "model-env")
    monkeypatch.setenv("LLM_API_MAX_TOKENS", "500")
    monkeypatch.setenv("LLM_API_REASONING_EFFORT", "none")
    make_provider(handler).generate("x")
    assert seen["url"] == "https://autre.test/openai/chat/completions"
    assert seen["body"]["model"] == "model-env"
    assert seen["body"]["max_tokens"] == 500
    assert seen["body"]["reasoning_effort"] == "none"


def test_hidden_reasoning_tokens_count_as_output():
    # Gemini : la réflexion est absente de completion_tokens mais comptée dans total_tokens.
    body = completion(prompt_tokens=75, completion_tokens=30, total_tokens=791)
    assert make_provider(reply(body)).generate("x").tokens_out == 716


@pytest.mark.parametrize("missing", ["LLM_API_BASE_URL", "LLM_API_MODEL"])
def test_missing_configuration_is_a_provider_error(monkeypatch, missing):
    monkeypatch.delenv(missing)
    calls = []
    provider = make_provider(lambda request: calls.append(request))
    with pytest.raises(ProviderError) as info:
        provider.generate("x")
    assert info.value.kind == "config"
    assert calls == []


def test_retries_temporary_errors_then_succeeds():
    answers = iter(
        [
            httpx.Response(503, json=[{"error": {"code": 503, "message": "high demand"}}]),
            httpx.Response(
                429, json={"error": {"message": "slow down"}}, headers={"retry-after": "3"}
            ),
            httpx.Response(200, json=completion()),
        ]
    )
    sleeps = []
    result = make_provider(lambda request: next(answers), sleeps=sleeps).generate("x")
    assert result.text == "Que vaut total au premier tour ?"
    assert sleeps == [1.0, 3.0]


@pytest.mark.parametrize(
    ("status", "body", "kind"),
    [
        (429, {"error": {"message": "quota"}}, "rate_limit"),
        (503, [{"error": {"code": 503, "message": "high demand"}}], "api_error"),
        (401, {"error": {"message": "unauthorized"}}, "auth"),
        (400, {"error": {"message": "Please pass a valid API key"}}, "auth"),
        (400, {"error": {"message": "bad request"}}, "api_error"),
    ],
)
def test_http_failures_become_provider_errors(status, body, kind):
    sleeps = []
    provider = make_provider(reply(body, status), sleeps=sleeps, max_retries=2)
    with pytest.raises(ProviderError) as info:
        provider.generate("x")
    assert info.value.kind == kind
    retried = status in (429, 503)
    assert len(sleeps) == (2 if retried else 0)


def test_error_message_comes_from_provider_body():
    provider = make_provider(reply([{"error": {"message": "high demand"}}], 503), max_retries=0)
    with pytest.raises(ProviderError, match="HTTP 503: high demand"):
        provider.generate("x")


@pytest.mark.parametrize(
    ("error", "kind"),
    [
        (httpx.ReadTimeout("trop long"), "timeout"),
        (httpx.ConnectError("injoignable"), "connection"),
    ],
)
def test_network_failures_become_provider_errors(error, kind):
    def handler(request):
        raise error

    sleeps = []
    with pytest.raises(ProviderError) as info:
        make_provider(handler, sleeps=sleeps, max_retries=1).generate("x")
    assert info.value.kind == kind
    assert sleeps == [1.0]


def test_refusal_is_a_provider_error():
    provider = make_provider(reply(completion(finish_reason="content_filter")))
    with pytest.raises(ProviderError) as info:
        provider.generate("x")
    assert info.value.kind == "refusal"


@pytest.mark.parametrize("text", ["  ", None])
def test_empty_answer_is_a_provider_error(text):
    provider = make_provider(reply(completion(text=text)))
    with pytest.raises(ProviderError) as info:
        provider.generate("x")
    assert info.value.kind == "empty"


def test_answer_without_choices_is_a_provider_error():
    with pytest.raises(ProviderError) as info:
        make_provider(reply({"model": "m"})).generate("x")
    assert info.value.kind == "api_error"


def test_real_client_builds_without_key(monkeypatch):
    monkeypatch.setenv("LLM_API_MAX_RETRIES", "5")
    monkeypatch.setenv("LLM_API_TIMEOUT_S", "12")
    provider = ApiProvider()
    assert provider.max_retries == 5
    assert provider.client.timeout.read == 12
