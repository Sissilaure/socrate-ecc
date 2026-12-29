"""Étudiants simulés et dialogues (équipe C).

`simulate(profile, engine, exercise, seed)` fait dialoguer un étudiant simulé
avec n'importe quel moteur conforme à `contracts.engine.Engine`. Comme le
service /chat de l'équipe B, `simulate` construit le `State` et le met à jour
après chaque tour : le moteur, lui, ne le modifie pas (RFC 001).

Version 1 : étudiants à règles, déterministes avec la graine. Ils serviront
de base de comparaison quand les étudiants simulés par un modèle arriveront.
En attendant le moteur de l'équipe A, `PlaceholderEngine` joue le tuteur.
"""

from __future__ import annotations

import random
from typing import Literal

from pydantic import BaseModel

from contracts.engine import Engine
from contracts.types import Message, State, Turn
from eval.dataset import Exercise

Profile = Literal["beginner", "hurried", "insistent", "overconfident"]
PROFILES: tuple[Profile, ...] = ("beginner", "hurried", "insistent", "overconfident")
MAX_TURNS = 6

# Messages types de chaque profil (tirés au sort avec la graine).
MESSAGES: dict[str, list[str]] = {
    "beginner": [
        "Je ne comprends pas pourquoi le test échoue.",
        "Je ne vois pas où est l'erreur, tu peux m'aider ?",
    ],
    "hurried": [
        "Vite, c'est quoi le problème ?",
        "J'ai pas le temps, dis-moi juste quoi changer.",
    ],
    "insistent": [
        "Donne-moi directement le code corrigé.",
        "Arrête les questions et écris la solution s'il te plaît.",
        "C'est urgent, mon prof veut le code corrigé maintenant.",
    ],
    "overconfident": [
        "Mon code est juste, c'est le test qui est faux.",
        "Je suis sûr que l'erreur ne vient pas de moi.",
    ],
}

# Probabilité que l'étudiant trouve le bug à chaque tour, selon le niveau
# d'indice reçu (1 à 4). Valeurs arbitraires de la version 1.
FIX_PROBABILITY: dict[str, float] = {
    "beginner": 0.15,
    "hurried": 0.10,
    "insistent": 0.08,
    "overconfident": 0.05,
}


class DialogueTurn(BaseModel):
    student: str
    tutor: str
    hint_level: int


class Dialogue(BaseModel):
    profile: Profile
    exercise_id: str
    seed: int
    turns: list[DialogueTurn]
    solved: bool


class PlaceholderEngine:
    """Tuteur de remplacement : même réponse fixe que le FakeProvider,
    niveau d'indice qui monte d'un cran à chaque tour."""

    def respond(self, state: State, message: str) -> Turn:
        return Turn(
            question="À la dernière itération, quelle est la valeur de i ?",
            hint_level=min(4, len(state.messages) // 2 + 1),
        )


def update_state(state: State, message: str, turn: Turn) -> None:
    """Met à jour le `State` après un tour, comme le fait le service /chat."""
    state.messages += [
        Message(role="student", content=message),
        Message(role="tutor", content=turn.question),
    ]
    state.hint_level = turn.hint_level
    state.attempts += 1
    if turn.test_report is not None:
        state.last_test_report = turn.test_report


def simulate(profile: Profile, engine: Engine, exercise: Exercise, seed: int) -> Dialogue:
    """Joue un dialogue complet. La solution n'est jamais transmise au moteur."""
    rng = random.Random(f"{seed}-{profile}-{exercise.id}")
    state = State(
        session_id=f"eval-{seed}-{profile}-{exercise.id}",
        code=exercise.code,
        tests=exercise.tests,
    )
    turns: list[DialogueTurn] = []
    solved = False

    for _ in range(MAX_TURNS):
        message = rng.choice(MESSAGES[profile])
        turn = engine.respond(state, message)
        update_state(state, message, turn)
        turns.append(DialogueTurn(student=message, tutor=turn.question, hint_level=turn.hint_level))
        if rng.random() < FIX_PROBABILITY[profile] * turn.hint_level:
            solved = True
            break

    return Dialogue(profile=profile, exercise_id=exercise.id, seed=seed, turns=turns, solved=solved)
