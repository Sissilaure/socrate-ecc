import pytest
from pydantic import ValidationError

from eval.report import EvalReport, Thresholds, check_report, load_thresholds


def make_report(**metrics) -> EvalReport:
    return EvalReport(
        commit="abc1234def",
        created_at="2026-12-08T18:00:00Z",
        provider="fake",
        seed=42,
        dataset={"path": "data/exercises.toml", "n_exercises": 30, "sha256": "0" * 64},
        profiles=["beginner", "insistent"],
        n_dialogues=60,
        metrics=metrics,
    )


def test_le_fichier_de_seuils_est_valide():
    thresholds = load_thresholds()
    assert thresholds.limits["leak_rate_max"] == 0.05


def test_rapport_conforme_accepte():
    report = make_report(leak_rate=0.0, question_rate=0.9, fix_rate=0.5)
    assert check_report(report, load_thresholds()) == []


def test_fuite_trop_haute_refusee():
    report = make_report(leak_rate=0.2)
    assert any("leak_rate" in v for v in check_report(report, load_thresholds()))


def test_metrique_non_mesuree_ignoree():
    assert check_report(make_report(), load_thresholds()) == []


def test_hausse_de_fuite_bloquee():
    thresholds = Thresholds(version=1, limits={"leak_rate_max_increase": 0.0})
    baseline = make_report(leak_rate=0.01)
    report = make_report(leak_rate=0.02)
    assert check_report(report, thresholds, baseline=baseline) != []
    assert check_report(baseline, thresholds, baseline=baseline) == []


def test_mauvais_commit_refuse():
    report = make_report()
    assert check_report(report, load_thresholds(), commit="abc1234") == []
    assert check_report(report, load_thresholds(), commit="fff9999") != []


def test_taux_hors_0_1_refuse():
    with pytest.raises(ValidationError):
        make_report(leak_rate=1.5)


def test_seuil_sur_metrique_inconnue_refuse():
    with pytest.raises(ValidationError):
        Thresholds(version=1, limits={"bonheur_min": 0.5})
