"""Ce qu'un modèle (local ou API) doit savoir faire. Implémenté par l'équipe B."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class Provider(Protocol):
    def generate(self, prompt: str) -> str:
        """Reçoit un prompt et renvoie le texte du modèle."""
        ...
