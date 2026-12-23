"""Création de l'état d'une conversation (tâche 8)."""

import uuid

from contracts.types import State


def new_session_id() -> str:
    """Identifiant unique d'une session, utilisé aussi par B et C pour joindre leurs logs."""
    return uuid.uuid4().hex


def new_state(code: str = "", tests: str = "") -> State:
    """État d'une nouvelle session, avec un identifiant unique."""
    return State(session_id=new_session_id(), code=code, tests=tests)
