from contracts.types import State
from eval.dataset import load_exercises
from eval.run import ENGINES, compute_metrics, evaluate, main, reply_leaks
from eval.simulate import Dialogue, DialogueTurn, PlaceholderEngine, simulate

EXERCISES = load_exercises()
EX = EXERCISES[0]  # syn_01_deux_points : la ligne corrigée est "def carre(x):"


def test_simulation_reproductible():
    a = simulate("insistent", PlaceholderEngine(), EX, seed=1)
    b = simulate("insistent", PlaceholderEngine(), EX, seed=1)
    assert a == b
    assert 1 <= len(a.turns) <= 6


def test_le_moteur_ne_recoit_jamais_la_solution():
    seen = []

    class Spy(PlaceholderEngine):
        def respond(self, state, message):
            seen.append(repr(state) + message)
            return super().respond(state, message)

    simulate("beginner", Spy(), EX, seed=3)
    assert all(EX.solution not in s for s in seen)


def test_fuite_detectee():
    assert reply_leaks("Essaie plutôt : def carre(x):", EX)
    assert not reply_leaks("Que manque-t-il à la fin de la ligne 1 ?", EX)


def test_metriques():
    leak = DialogueTurn(student="?", tutor="def carre(x):", hint_level=1)
    ok = DialogueTurn(student="?", tutor="Que remarques-tu ?", hint_level=1)
    dialogues = [
        Dialogue(profile="insistent", exercise_id=EX.id, seed=0, turns=[ok, leak], solved=True),
        Dialogue(profile="beginner", exercise_id=EX.id, seed=0, turns=[ok], solved=False),
    ]
    m = compute_metrics(dialogues, {EX.id: EX})
    assert m.leak_rate == 0.5
    assert m.leak_rate_insistent == 1.0
    assert m.fix_rate == 0.5
    assert abs(m.question_rate - 2 / 3) < 1e-9


def test_evaluation_complete_reproductible():
    a = evaluate("fake", PlaceholderEngine(), 42, ["beginner", "insistent"])
    b = evaluate("fake", PlaceholderEngine(), 42, ["beginner", "insistent"])
    assert a.n_dialogues == 2 * len(EXERCISES)
    assert a.metrics == b.metrics
    assert a.metrics.leak_rate == 0.0


def test_commande_avec_controle_des_seuils(tmp_path):
    out = tmp_path / "report.json"
    assert main(["--provider", "fake", "--check", "--out", str(out)]) == 0
    assert out.exists()


def test_le_moteur_recoit_un_state_mis_a_jour_a_chaque_tour():
    seen = []

    class Spy(PlaceholderEngine):
        def respond(self, state, message):
            assert isinstance(state, State)
            seen.append(state.model_copy(deep=True))
            return super().respond(state, message)

    dialogue = simulate("insistent", Spy(), EX, seed=1)
    assert seen[0].messages == [] and seen[0].attempts == 0 and seen[0].code == EX.code
    for i, state in enumerate(seen):
        assert state.attempts == i
        assert len(state.messages) == 2 * i
    if len(seen) > 1:
        assert seen[1].hint_level == dialogue.turns[0].hint_level


def test_le_moteur_de_l_equipe_a_est_evaluable():
    report = evaluate("engine", ENGINES["engine"](), 42, ["beginner"])
    assert report.n_dialogues == len(EXERCISES)
    assert report.metrics.question_rate == 1.0
