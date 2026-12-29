"""Tests de l'ApiProvider sans clé ni réseau : le client de l'API est simulé."""

from types import SimpleNamespace

import anthropic
import httpx2
import pytest

from contracts.provider import Provider
from gateway.api import ApiProvider
from gateway.generation import Generation, ProviderError

REQUEST = httpx2.Request("POST", "https://api.example.test/v1/messages")


@pytest.fixture(autouse=True)
def api_model(monkeypatch):
    """Le modèle n'a pas de valeur par défaut : les tests en fixent un."""
    monkeypatch.setenv("LLM_API_MODEL", "model-test")


def make_response(text="Que vaut total au premier tour ?", stop_reason="end_turn", **usage):
    return SimpleNamespace(
        model="model-test",
        stop_reason=stop_reason,
        content=[
            SimpleNamespace(type="thinking", thinking=""),
            SimpleNamespace(type="text", text=text),
        ],
        usage=SimpleNamespace(
            input_tokens=usage.get("input_tokens", 120),
            output_tokens=usage.get("output_tokens", 15),
            cache_creation_input_tokens=usage.get("cache_creation_input_tokens"),
            cache_read_input_tokens=usage.get("cache_read_input_tokens"),
        ),
    )


class FakeClient:
    """Imite `client.beta.messages.create` : renvoie une réponse ou lève une erreur."""

    def __init__(self, result):
        self.result = result
        self.calls = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def status_error(cls, status):
    return cls("erreur", response=httpx2.Response(status, request=REQUEST), body=None)


def test_respects_provider_contract():
    assert isinstance(ApiProvider(client=FakeClient(make_response())), Provider)


def test_generate_returns_text_tokens_and_latency():
    provider = ApiProvider(client=FakeClient(make_response()), model="model-test")
    result = provider.generate("Mon code ne marche pas")
    assert isinstance(result, Generation)
    assert result.text == "Que vaut total au premier tour ?"
    assert (result.tokens_in, result.tokens_out) == (120, 15)
    assert result.model == "model-test"
    assert result.latency_ms >= 0


def test_cached_tokens_count_as_input():
    response = make_response(cache_creation_input_tokens=30, cache_read_input_tokens=50)
    result = ApiProvider(client=FakeClient(response)).generate("x")
    assert result.tokens_in == 200


def test_sends_prompt_model_and_fallbacks():
    client = FakeClient(make_response())
    ApiProvider(client=client, model="model-test").generate("le prompt")
    call = client.calls[0]
    assert call["model"] == "model-test"
    assert call["messages"] == [{"role": "user", "content": "le prompt"}]
    assert call["fallbacks"] == "default"


def test_model_comes_from_environment(monkeypatch):
    monkeypatch.setenv("LLM_API_MODEL", "model-env")
    assert ApiProvider(client=FakeClient(make_response())).model == "model-env"


@pytest.mark.parametrize(
    ("error", "kind"),
    [
        (status_error(anthropic.RateLimitError, 429), "rate_limit"),
        (anthropic.APITimeoutError(request=REQUEST), "timeout"),
        (anthropic.APIConnectionError(request=REQUEST), "connection"),
        (status_error(anthropic.AuthenticationError, 401), "auth"),
        (status_error(anthropic.InternalServerError, 500), "api_error"),
    ],
)
def test_api_failures_become_provider_errors(error, kind):
    provider = ApiProvider(client=FakeClient(error))
    with pytest.raises(ProviderError) as info:
        provider.generate("x")
    assert info.value.kind == kind


def test_missing_model_is_a_provider_error(monkeypatch):
    monkeypatch.delenv("LLM_API_MODEL")
    client = FakeClient(make_response())
    with pytest.raises(ProviderError) as info:
        ApiProvider(client=client).generate("x")
    assert info.value.kind == "config"
    assert client.calls == []


def test_refusal_is_a_provider_error():
    provider = ApiProvider(client=FakeClient(make_response(stop_reason="refusal")))
    with pytest.raises(ProviderError) as info:
        provider.generate("x")
    assert info.value.kind == "refusal"


def test_empty_answer_is_a_provider_error():
    provider = ApiProvider(client=FakeClient(make_response(text="  ")))
    with pytest.raises(ProviderError) as info:
        provider.generate("x")
    assert info.value.kind == "empty"


def test_max_tokens_default_and_environment(monkeypatch):
    client = FakeClient(make_response())
    ApiProvider(client=client).generate("x")
    assert client.calls[0]["max_tokens"] == 2000
    monkeypatch.setenv("LLM_API_MAX_TOKENS", "500")
    assert ApiProvider(client=client).max_tokens == 500


def test_real_client_builds_without_key(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setenv("LLM_API_MAX_RETRIES", "5")
    provider = ApiProvider()
    assert provider.client.max_retries == 5
