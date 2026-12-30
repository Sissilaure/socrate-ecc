"""Ce que le banc d'évaluation doit exposer. Implémenté par l'équipe C."""

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class Evaluator(Protocol):
    def simulate(self, profile: str, engine_url: str) -> Any:
        """Joue un dialogue avec un étudiant simulé (type Dialogue à définir par C)."""
        ...

    def judge(self, dialogue: Any, rubric: Any) -> dict[str, float]:
        """Note un dialogue, un score par critère."""
        ...
