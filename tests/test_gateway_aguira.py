from pathlib import Path
from fastapi.testclient import TestClient
from contracts.provider import ModelReply
from gateway.main import create_app
from gateway.storage import SessionStore
from gateway.router.escalation import RoutingState, should_escalate


class CloudStub:
    def generate(self, messages):
        return ModelReply(text="Quelle condition échoue ?", model="api-test", latency_ms=5.0)


def test_chat_creates_and_persists_session(tmp_path: Path):
    app = create_app(store=SessionStore(tmp_path / "test.sqlite3"), api_provider=CloudStub())
    client = TestClient(app)
    first = client.post("/chat", json={"message": "mon code plante"})
    assert first.status_code == 200
    info = first.json()
    assert info["model"] == "fake"
    assert info["response"].endswith("?")
    second = client.post("/chat", json={"message": "je cherche", "session_id": info["session_id"]})
    assert second.status_code == 200
    history = client.get(f"/sessions/{info['session_id']}").json()["messages"]
    assert [entry["role"] for entry in history] == ["user", "assistant", "user", "assistant"]


def test_unknown_session_returns_404(tmp_path: Path):
    client = TestClient(create_app(store=SessionStore(tmp_path / "test.sqlite3")))
    assert client.post("/chat", json={"message": "hello", "session_id": "missing"}).status_code == 404


def test_router_stays_local_until_conditions_met():
    assert not should_escalate(RoutingState(hint_level=3, failed_attempts_after_final_hint=3))
    assert not should_escalate(RoutingState(hint_level=4, failed_attempts_after_final_hint=1))
    assert not should_escalate(RoutingState(hint_level=4, failed_attempts_after_final_hint=2, tests_passing=True))
    assert should_escalate(RoutingState(hint_level=4, failed_attempts_after_final_hint=2))
    assert should_escalate(RoutingState(provider="api"))


def test_api_escalation_keeps_history(tmp_path: Path):
    client = TestClient(create_app(store=SessionStore(tmp_path / "test.sqlite3"), api_provider=CloudStub()))
    sid = client.post("/chat", json={"message": "bug"}).json()["session_id"]
    response = client.patch(f"/sessions/{sid}/routing", json={
        "hint_level": 4, "failed_attempts_after_final_hint": 2, "tests_passing": False
    })
    assert response.status_code == 200 and response.json()["should_escalate"]
    reply = client.post("/chat", json={"session_id": sid, "message": "still broken"}).json()
    assert reply["model"] == "api-test"
    assert len(client.get(f"/sessions/{sid}").json()["messages"]) == 4


def test_api_missing_returns_503_without_saving_user_message(tmp_path: Path):
    client = TestClient(create_app(store=SessionStore(tmp_path / "test.sqlite3")))
    sid = client.post("/chat", json={"message": "bug"}).json()["session_id"]
    client.patch(f"/sessions/{sid}/routing", json={
        "hint_level": 4, "failed_attempts_after_final_hint": 2, "tests_passing": False
    })
    assert client.post("/chat", json={"session_id": sid, "message": "retry"}).status_code == 503
    assert len(client.get(f"/sessions/{sid}").json()["messages"]) == 2
