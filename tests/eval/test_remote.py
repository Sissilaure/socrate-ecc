import httpx
from fastapi.testclient import TestClient

from eval.dataset import load_exercises
from eval.remote import simulate_remote, simulate_url
from eval.run import evaluate
from gateway.main import app

EXERCISES = load_exercises()
EX = EXERCISES[0]


def test_dialogue_contre_le_vrai_chat():
    dialogue = simulate_remote("beginner", TestClient(app), EX, seed=1)
    assert 1 <= len(dialogue.turns) <= 6
    assert all(t.tutor.endswith("?") for t in dialogue.turns)


def test_le_session_id_est_renvoye_et_la_solution_jamais_envoyee():
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request.read().decode())
        body = httpx.Response(200, content=request.content).json()
        return httpx.Response(
            200,
            json={
                "session_id": body["session_id"] or "s-1",
                "reply": "Que vaut x ?",
                "hint_level": 1,
                "solved": False,
            },
        )

    client = httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler))
    dialogue = simulate_remote("insistent", client, EX, seed=2)
    assert len(requests) == len(dialogue.turns)
    assert '"session_id":null' in requests[0].replace(" ", "")
    assert all('"session_id":"s-1"' in r.replace(" ", "") for r in requests[1:])
    assert all(EX.solution not in r for r in requests)


def test_le_serveur_peut_declarer_le_bug_corrige():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"session_id": "s", "reply": "Bravo ?", "hint_level": 1, "solved": True}
        )

    client = httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler))
    dialogue = simulate_remote("overconfident", client, EX, seed=3)
    assert dialogue.solved and len(dialogue.turns) == 1


def test_simulate_url_respecte_la_signature_du_contrat(monkeypatch):
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: TestClient(app))
    dialogue = simulate_url("hurried", "http://localhost:8000")
    assert dialogue.profile == "hurried"
    assert dialogue.exercise_id in {ex.id for ex in EXERCISES}


def test_evaluation_complete_par_http():
    client = TestClient(app)
    report = evaluate(
        "http", None, 42, ["beginner"], play=lambda p, ex: simulate_remote(p, client, ex, 42)
    )
    assert report.provider == "http"
    assert report.n_dialogues == len(EXERCISES)
    assert report.metrics.question_rate == 1.0
