from collections import Counter

import pytest

from eval.dataset import check_exercise, load_exercises

EXERCISES = load_exercises()


def test_au_moins_30_cas():
    assert len(EXERCISES) >= 30


def test_les_trois_types_sont_couverts():
    counts = Counter(ex.error_type for ex in EXERCISES)
    assert set(counts) == {"syntax", "runtime", "logic"}
    assert min(counts.values()) >= 5


@pytest.mark.parametrize("exercise", EXERCISES, ids=lambda ex: ex.id)
def test_exercice_coherent(exercise):
    assert check_exercise(exercise) == []


def test_detecte_une_annotation_fausse():
    ex = EXERCISES[0].model_copy(update={"error_type": "logic", "line": 2})
    problems = check_exercise(ex)
    assert any("attendu assertion_error" in p for p in problems)
    assert any("ligne annotée 2" in p for p in problems)


def test_detecte_une_solution_fausse():
    ex = EXERCISES[0].model_copy(update={"solution": EXERCISES[0].code})
    assert any("solution ne passe pas" in p for p in check_exercise(ex))
