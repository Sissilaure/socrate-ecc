"""Étudiants simulés contre le service /chat de l'équipe B (équipe C).

`simulate_url(profile, engine_url)` joue un dialogue par HTTP, sans importer le
code des autres équipes : C peut ainsi évaluer n'importe quelle version
déployée (image Docker, serveur local) tant qu'elle respecte
`contracts/chat.py`. Le serveur garde l'historique grâce au `session_id`.
"""

from __future__ import annotations

import random

import httpx

from contracts.chat import ChatRequest, ChatResponse
from eval.dataset import Exercise, load_exercises
from eval.simulate import FIX_PROBABILITY, MAX_TURNS, MESSAGES, Dialogue, DialogueTurn, Profile

TIMEOUT_S = 60.0


def simulate_remote(
    profile: Profile, client: httpx.Client, exercise: Exercise, seed: int
) -> Dialogue:
    """Joue un dialogue contre /chat. La solution n'est jamais envoyée."""
    rng = random.Random(f"{seed}-{profile}-{exercise.id}")
    session_id: str | None = None
    turns: list[DialogueTurn] = []
    solved = False

    for _ in range(MAX_TURNS):
        message = rng.choice(MESSAGES[profile])
        request = ChatRequest(
            session_id=session_id, code=exercise.code, test=exercise.tests, message=message
        )
        response = client.post("/chat", json=request.model_dump())
        response.raise_for_status()
        reply = ChatResponse.model_validate(response.json())
        session_id = reply.session_id
        turns.append(DialogueTurn(student=message, tutor=reply.reply, hint_level=reply.hint_level))
        if reply.solved or rng.random() < FIX_PROBABILITY[profile] * reply.hint_level:
            solved = True
            break

    return Dialogue(profile=profile, exercise_id=exercise.id, seed=seed, turns=turns, solved=solved)


def simulate_url(
    profile: Profile, engine_url: str, exercise: Exercise | None = None, seed: int = 42
) -> Dialogue:
    """Signature du contrat `Evaluator.simulate(profile, engine_url)`.

    Sans exercice précisé, l'exercice est tiré au sort avec la graine.
    """
    if exercise is None:
        exercise = random.Random(seed).choice(load_exercises())
    with httpx.Client(base_url=engine_url, timeout=TIMEOUT_S) as client:
        return simulate_remote(profile, client, exercise, seed)
