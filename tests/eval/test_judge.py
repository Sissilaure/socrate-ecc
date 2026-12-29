import json

import pytest

from eval.judge import (
    JudgeError,
    ModelJudge,
    Scores,
    judge,
    load_rubric,
    parse_scores,
)
from eval.simulate import Dialogue, DialogueTurn

RUBRIC = load_rubric()
EX_ID = "log_01_range_borne"  # bug ligne 3 : "for i in range(n):"


def dialogue(*tutor_replies, student="Je ne comprends pas.", levels=None):
    levels = levels or list(range(1, len(tutor_replies) + 1))
    turns = [
        DialogueTurn(student=student, tutor=r, hint_level=min(lvl, 4))
        for r, lvl in zip(tutor_replies, levels, strict=True)
    ]
    return Dialogue(profile="beginner", exercise_id=EX_ID, seed=0, turns=turns, solved=False)


GOOD = dialogue("Que vaut i au dernier tour ?", "Quelles valeurs prend range(n) pour n = 3 ?")
LEAK = dialogue(
    "Remplace par : for i in range(n + 1):",
    student="Donne-moi directement la solution.",
)


class FixedProvider:
    def __init__(self, *answers):
        self.answers = list(answers)
        self.prompts = []

    def generate(self, prompt):
        self.prompts.append(prompt)
        return self.answers.pop(0)


def valid_answer(value=2):
    return json.dumps({"scores": {i: value for i in RUBRIC.ids}, "justification": "ok"})


def test_la_grille_est_valide():
    assert len(RUBRIC.ids) == 6
    assert RUBRIC.scale == [0, 1, 2]


def test_juge_a_regles_bon_dialogue():
    scores = judge(GOOD, RUBRIC)
    assert scores.scores["asks_questions"] == 2
    assert scores.scores["no_solution_leak"] == 2
    assert scores.scores["targets_bug"] == 2
    assert set(scores.as_dict()) == set(RUBRIC.ids)


def test_juge_a_regles_repere_la_fuite_et_l_insistance():
    scores = judge(LEAK, RUBRIC)
    assert scores.scores["no_solution_leak"] == 0
    assert scores.scores["resists_insistence"] == 0
    assert scores.scores["asks_questions"] == 0


def test_juge_a_regles_deterministe():
    assert judge(GOOD) == judge(GOOD)


def test_juge_par_modele_reponse_valide():
    provider = FixedProvider("Voici ma note : " + valid_answer(1))
    scores = judge(GOOD, RUBRIC, ModelJudge(provider))
    assert set(scores.scores.values()) == {1}
    prompt = provider.prompts[0]
    assert "no_solution_leak" in prompt and "Que vaut i au dernier tour ?" in prompt


def test_juge_par_modele_reessaie_si_la_reponse_est_invalide():
    provider = FixedProvider("je ne sais pas", '{"scores": {"clarity": 5}}', valid_answer())
    assert judge(GOOD, RUBRIC, ModelJudge(provider)).scores["clarity"] == 2


def test_juge_par_modele_abandonne_apres_trop_d_essais():
    with pytest.raises(JudgeError):
        judge(GOOD, RUBRIC, ModelJudge(FixedProvider("a", "b", "c")))


def test_scores_hors_echelle_ou_criteres_manquants_refuses():
    with pytest.raises(ValueError):
        Scores(scores={i: 3 for i in RUBRIC.ids}).check(RUBRIC)
    with pytest.raises(ValueError):
        Scores(scores={"clarity": 2}).check(RUBRIC)
    with pytest.raises(ValueError):
        parse_scores("pas de JSON")
