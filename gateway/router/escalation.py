"""Règle d'escalade, fondée exclusivement sur les résultats du moteur A."""

import json
from dataclasses import dataclass
from pathlib import Path

from contracts.types import State

CONFIG = json.loads(Path(__file__).with_name("config.json").read_text(encoding="utf-8"))
FINAL_HINT = CONFIG["final_hint_level"]
K = CONFIG["failed_attempts_threshold"]


@dataclass(frozen=True)
class RoutingState:
    provider: str = "slm"
    failed_attempts_after_final_hint: int = 0


def should_escalate(session: State, routing: RoutingState) -> bool:
    report = session.last_test_report
    return (
        routing.provider == "slm"
        and session.hint_level >= FINAL_HINT
        and report is not None
        and not report.passed
        and routing.failed_attempts_after_final_hint >= K
    )
