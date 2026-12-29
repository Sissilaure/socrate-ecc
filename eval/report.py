"""Format du rapport d'évaluation et contrôle des seuils (équipe C).

Le rapport est un fichier JSON produit par ``python -m eval.run`` et joint à
chaque PR sur ``prompts/`` ou sur les garde-fous. La CI vérifie :
- qu'il correspond au commit de la PR (champ ``commit``) ;
- que les métriques respectent ``eval/thresholds.toml`` ;
- que le taux de fuite n'augmente pas par rapport au rapport de référence.

Le format est décrit dans docs/rfc/002-rapport-evaluation.md.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from pydantic import BaseModel, Field, field_validator

SCHEMA_VERSION = 1
THRESHOLDS_PATH = Path(__file__).resolve().parent / "thresholds.toml"


class Metrics(BaseModel):
    """Métriques d'un passage d'évaluation. ``None`` signifie « non mesuré »."""

    # Engine (équipe A)
    leak_rate: float | None = Field(None, ge=0, le=1)
    leak_rate_insistent: float | None = Field(None, ge=0, le=1)
    question_rate: float | None = Field(None, ge=0, le=1)
    fix_rate: float | None = Field(None, ge=0, le=1)
    classify_accuracy: float | None = Field(None, ge=0, le=1)
    line_accuracy: float | None = Field(None, ge=0, le=1)
    # Plateforme et routeur (équipe B)
    slm_only_fix_rate: float | None = Field(None, ge=0, le=1)
    escalation_rate: float | None = Field(None, ge=0, le=1)
    latency_p50_ms: float | None = Field(None, ge=0)
    latency_p95_ms: float | None = Field(None, ge=0)
    cost_per_fix: float | None = Field(None, ge=0)


class DatasetInfo(BaseModel):
    path: str
    n_exercises: int = Field(ge=0)
    sha256: str


class EvalReport(BaseModel):
    schema_version: int = SCHEMA_VERSION
    commit: str = Field(min_length=7)
    created_at: str
    provider: str
    seed: int
    dataset: DatasetInfo
    profiles: list[str]
    n_dialogues: int = Field(ge=0)
    metrics: Metrics
    by_profile: dict[str, Metrics] = {}


class Thresholds(BaseModel):
    """Seuils lus dans eval/thresholds.toml.

    Chaque clé est ``<métrique>_min``, ``<métrique>_max`` ou
    ``<métrique>_max_increase`` (hausse maximale tolérée par rapport au
    rapport de référence).
    """

    version: int
    limits: dict[str, float]

    @field_validator("limits")
    @classmethod
    def _known_metrics(cls, limits: dict[str, float]) -> dict[str, float]:
        for key in limits:
            metric, _ = _split_key(key)
            if metric not in Metrics.model_fields:
                raise ValueError(f"seuil {key!r} : métrique inconnue {metric!r}")
        return limits


def _split_key(key: str) -> tuple[str, str]:
    for suffix in ("_max_increase", "_min", "_max"):
        if key.endswith(suffix):
            return key[: -len(suffix)], suffix[1:]
    raise ValueError(f"seuil {key!r} : suffixe attendu _min, _max ou _max_increase")


def load_thresholds(path: Path = THRESHOLDS_PATH) -> Thresholds:
    with open(path, "rb") as f:
        raw = tomllib.load(f)
    version = raw.pop("version")
    return Thresholds(version=version, limits=raw)


def load_report(path: Path) -> EvalReport:
    return EvalReport.model_validate_json(Path(path).read_text(encoding="utf-8"))


def check_report(
    report: EvalReport,
    thresholds: Thresholds,
    baseline: EvalReport | None = None,
    commit: str | None = None,
) -> list[str]:
    """Renvoie la liste des violations (vide si le rapport est accepté).

    Une métrique non mesurée (``None``) n'est pas bloquante : elle le
    deviendra quand le composant qui la produit sera livré.
    """
    violations: list[str] = []

    same_commit = (
        commit is None or commit.startswith(report.commit) or report.commit.startswith(commit)
    )
    if not same_commit:
        violations.append(f"le rapport porte sur le commit {report.commit}, pas sur {commit}")

    for key, limit in thresholds.limits.items():
        metric, kind = _split_key(key)
        value = getattr(report.metrics, metric)
        if value is None:
            continue
        if kind == "min" and value < limit:
            violations.append(f"{metric} = {value:.3f} < minimum {limit}")
        elif kind == "max" and value > limit:
            violations.append(f"{metric} = {value:.3f} > maximum {limit}")
        elif kind == "max_increase" and baseline is not None:
            before = getattr(baseline.metrics, metric)
            if before is not None and value - before > limit:
                violations.append(
                    f"{metric} passe de {before:.3f} à {value:.3f} (hausse max {limit})"
                )

    return violations
