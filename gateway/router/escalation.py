"""SLM-first escalation policy (provisional until Team A's TestReport is known)."""
from dataclasses import dataclass
import json
from pathlib import Path

CONFIG_PATH = Path(__file__).with_name("config.json")


@dataclass(frozen=True)
class RoutingState:
    hint_level: int = 1
    failed_attempts_after_final_hint: int = 0
    tests_passing: bool = False
    provider: str = "slm"


def should_escalate(session: RoutingState, *, config_path: Path = CONFIG_PATH) -> bool:
    """Escalate only after the final hint and enough failed attempts.

    Once escalated, a session stays on API. Team A must supply the test signal.
    """
    if session.provider == "api":
        return True
    config = json.loads(config_path.read_text(encoding="utf-8"))
    return (
        not session.tests_passing
        and session.hint_level >= config["final_hint_level"]
        and session.failed_attempts_after_final_hint >= config["failed_attempts_threshold"]
    )
