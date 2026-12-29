import json

import httpx
import pytest

from contracts.provider import Provider
from gateway.slm.ollama_provider import OllamaProvider


def make_provider(handler) -> OllamaProvider:
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return OllamaProvider(model="test-model", host="http://ollama.test", client=client)


def test_respects_provider_contract():
    provider = make_provider(lambda request: httpx.Response(200, json={"response": "ok"}))
    assert isinstance(provider, Provider)


def test_generate_returns_clean_text_and_disables_thinking():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"response": "  Quelle est la valeur de i ?  "})

    provider = make_provider(handler)
    assert provider.generate("mon prompt") == "Quelle est la valeur de i ?"
    assert seen["url"] == "http://ollama.test/api/generate"
    assert seen["body"]["model"] == "test-model"
    assert seen["body"]["prompt"] == "mon prompt"
    assert seen["body"]["stream"] is False
    assert seen["body"]["think"] is False


def test_http_error_is_raised():
    provider = make_provider(lambda request: httpx.Response(500))
    with pytest.raises(httpx.HTTPStatusError):
        provider.generate("mon prompt")