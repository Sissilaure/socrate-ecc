from fastapi.testclient import TestClient

from contracts.chat import ChatResponse
from gateway.main import app

client = TestClient(app)

PAYLOAD = {
    "code": "def f(x):\n    return x - 1\n",
    "test": "assert f(1) == 1",
    "message": "Mon code ne marche pas",
}


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_chat_respects_contract():
    res = client.post("/chat", json=PAYLOAD)
    assert res.status_code == 200
    body = ChatResponse.model_validate(res.json())
    assert body.session_id
    assert body.reply.endswith("?")
    assert 1 <= body.hint_level <= 4


def test_chat_keeps_session_id():
    first = client.post("/chat", json=PAYLOAD).json()
    second = client.post("/chat", json={**PAYLOAD, "session_id": first["session_id"]}).json()
    assert second["session_id"] == first["session_id"]


def test_chat_is_deterministic_with_fake_provider():
    a = client.post("/chat", json=PAYLOAD).json()["reply"]
    b = client.post("/chat", json=PAYLOAD).json()["reply"]
    assert a == b


def test_chat_rejects_missing_fields():
    assert client.post("/chat", json={"message": "hello"}).status_code == 422


def test_index_page_is_served():
    res = client.get("/")
    assert res.status_code == 200
    assert "SOCRATE" in res.text
