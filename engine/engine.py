"""Moteur socratique (tâche 9) : version provisoire.

Le niveau d'indice monte d'un cran à chaque tour et la question vient du modèle.
Le diagnostic, les prompts et les garde-fous remplaceront ces placeholders
aux tâches 16, 18, 20, 21 et 27.
"""

from contracts.provider import Provider
from contracts.types import State, Turn

MAX_HINT_LEVEL = 4


class SocraticEngine:
    """Respecte le contrat `contracts.engine.Engine`."""

    def __init__(self, provider: Provider) -> None:
        self.provider = provider

    def respond(self, state: State, message: str) -> Turn:
        # L'équipe C passe pour l'instant un dict : on l'accepte aussi.
        if not isinstance(state, State):
            state = State.model_validate(state)

        # Un tour = un message de l'étudiant et une réponse du tuteur.
        level = min(MAX_HINT_LEVEL, len(state.messages) // 2 + 1)
        question = self.provider.generate(self._build_prompt(state, message, level))
        return Turn(question=question, hint_level=level)

    @staticmethod
    def _build_prompt(state: State, message: str, level: int) -> str:
        return (
            "Tu es un tuteur socratique. Pose une seule question, ne donne jamais la solution.\n"
            f"Niveau d'indice : {level}\n"
            f"Code de l'étudiant :\n{state.code}\n"
            f"Message de l'étudiant : {message}"
        )
