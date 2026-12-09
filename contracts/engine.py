"""Ce que le moteur socratique doit exposer. Implémenté par l'équipe A."""

from typing import Protocol, runtime_checkable

from contracts.types import State, Turn


@runtime_checkable
class Engine(Protocol):
    def respond(self, state: State, message: str) -> Turn:
        """Traite un message de l'étudiant et renvoie un tour de dialogue."""
        ...
