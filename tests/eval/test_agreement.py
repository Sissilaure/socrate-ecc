import pytest

from eval.agreement import agreement, agreement_by_criterion, cohen_kappa


def test_accord_parfait():
    assert cohen_kappa([0, 1, 2, 1], [0, 1, 2, 1]) == 1.0


def test_valeur_de_reference():
    # po = 0.8, pe = 0.48, kappa = 0.32 / 0.52
    assert cohen_kappa([0, 1, 1, 0, 1], [0, 1, 0, 0, 1]) == pytest.approx(0.6154, abs=1e-4)


def test_accord_pire_que_le_hasard():
    assert cohen_kappa([0, 1, 0, 1], [1, 0, 1, 0]) == pytest.approx(-1.0)


def test_meme_note_partout():
    assert cohen_kappa([2, 2, 2], [2, 2, 2]) == 1.0


def test_ponderation_quadratique_moins_severe_pour_un_petit_ecart():
    human = [0, 1, 2, 2, 1, 0]
    close = [0, 2, 2, 1, 1, 0]  # écarts de 1
    assert cohen_kappa(human, close, "quadratic") > cohen_kappa(human, close)


def test_valeur_de_reference_quadratique():
    # écarts observés : 2 fois 1 cran -> 2 x 0.25 / 6 = 0.0833
    # écarts attendus (notes réparties 2-2-2) : 3 / 9 = 0.3333
    # kappa = 1 - 0.0833 / 0.3333 = 0.75 (même valeur que sklearn, weights="quadratic")
    a, b = [0, 1, 2, 2, 1, 0], [0, 2, 2, 1, 1, 0]
    assert cohen_kappa(a, b, "quadratic") == pytest.approx(0.75)


def test_accord_par_critere_et_global():
    human = [{"clarity": 2, "no_solution_leak": 2}, {"clarity": 1, "no_solution_leak": 0}]
    judge = [{"clarity": 2, "no_solution_leak": 2}, {"clarity": 2, "no_solution_leak": 0}]
    by_criterion = agreement_by_criterion(human, judge)
    assert by_criterion["no_solution_leak"] == 1.0
    assert by_criterion["clarity"] < 1.0
    assert agreement(human, judge) == pytest.approx(sum(by_criterion.values()) / 2)


def test_listes_simples():
    assert agreement([0, 1, 1, 0, 1], [0, 1, 0, 0, 1]) == pytest.approx(0.6154, abs=1e-4)


def test_entrees_invalides():
    with pytest.raises(ValueError):
        cohen_kappa([0, 1], [0])
    with pytest.raises(ValueError):
        cohen_kappa([], [])
