"""Tests du service intégré aux contrats actuels, sans réseau ni GPU."""

from fastapi.testclient import TestClient

from contracts.fake_provider import FakeProvider
from contracts.types import State, TestReport, Turn
from gateway.main import create_app
from gateway.router.escalation import K, RoutingState, should_escalate
from gateway.storage import SessionStore

PAYLOAD = {"code": "x = 1", "test": "assert x == 2", "message": "Aide-moi"}


def test_chat_contract_and_persistence(tmp_path):
    path = tmp_path / "sessions.sqlite3"
    client = TestClient(create_app(SessionStore(path), FakeProvider()))
    response = client.post("/chat", json=PAYLOAD)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"session_id", "reply", "hint_level", "solved"}
    sid = body["session_id"]
    # Nouvelle instance : l'historique survit au redémarrage.
    store = SessionStore(path)
    client = TestClient(create_app(store, FakeProvider()))
    assert client.post("/chat", json={**PAYLOAD, "session_id": sid}).status_code == 200
    state, routing, revision = store.load(sid)
    assert [m.role for m in state.messages] == ["student", "tutor"] * 2
    assert state.code == PAYLOAD["code"] and state.tests == PAYLOAD["test"]
    assert routing.provider == "slm" and revision == 2


def test_escalation_requires_real_failed_tests():
    state = State(session_id="s", hint_level=4)
    route = RoutingState("slm", K)
    assert not should_escalate(state, route)
    state.last_test_report = TestReport(passed=True, n_passed=1, n_failed=0)
    assert not should_escalate(state, route)
    state.last_test_report = TestReport(passed=False, n_passed=0, n_failed=1)
    assert not should_escalate(state, RoutingState("slm", K - 1))
    state.hint_level = 3
    assert not should_escalate(state, route)
    state.hint_level = 4
    assert should_escalate(state, route)


class RecordedProvider:
    def __init__(self, text):
        self.text = text
        self.calls = 0

    def generate(self, prompt):
        self.calls += 1
        return self.text


class ReportingEngine:
    """Double de test du futur moteur A : aucun code étudiant n'est exécuté."""

    def __init__(self, provider):
        self.provider = provider

    def respond(self, state, message):
        return Turn(question=self.provider.generate(message), hint_level=4,
                    test_report=TestReport(passed=False, n_passed=0, n_failed=1))


def test_escalation_preserves_session(tmp_path):
    store = SessionStore(tmp_path / "s.sqlite3")
    local, cloud = RecordedProvider("Local ?"), RecordedProvider("Cloud ?")
    client = TestClient(create_app(store, local, cloud, ReportingEngine))
    sid = client.post("/chat", json=PAYLOAD).json()["session_id"]
    for _ in range(K):
        assert client.post("/chat", json={**PAYLOAD, "session_id": sid}).json()["reply"] == "Local ?"
    result = client.post("/chat", json={**PAYLOAD, "session_id": sid}).json()
    assert result["reply"] == "Cloud ?" and result["session_id"] == sid
    state, routing, _ = store.load(sid)
    assert routing.provider == "api"
    assert len(state.messages) == 2 * (K + 2)
    assert local.calls == K + 1 and cloud.calls == 1


def test_no_report_never_triggers_api(tmp_path):
    store = SessionStore(tmp_path / "s.sqlite3")
    cloud = RecordedProvider("Cloud ?")
    client = TestClient(create_app(store, FakeProvider(), cloud))
    sid = client.post("/chat", json=PAYLOAD).json()["session_id"]
    for _ in range(7):
        assert client.post("/chat", json={**PAYLOAD, "session_id": sid}).status_code == 200
    assert cloud.calls == 0


def test_missing_api_not_silently_replaced(tmp_path):
    store = SessionStore(tmp_path / "s.sqlite3")
    client = TestClient(create_app(store, FakeProvider(), engine_factory=ReportingEngine))
    sid = client.post("/chat", json=PAYLOAD).json()["session_id"]
    for _ in range(K):
        client.post("/chat", json={**PAYLOAD, "session_id": sid})
    assert client.post("/chat", json={**PAYLOAD, "session_id": sid}).status_code == 503
    assert len(store.load(sid)[0].messages) == 2 * (K + 1)
