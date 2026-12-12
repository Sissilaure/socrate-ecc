"""Résultat d'un appel à un modèle, proposé par la RFC 003.

Provisoire : ces types iront dans contracts/ une fois la RFC 003 approuvée.
"""

from pydantic import BaseModel, Field


class Generation(BaseModel):
    """Ce que renvoie un provider : le texte, et de quoi calculer coût et latence."""

    text: str
    model: str
    tokens_in: int = Field(ge=0)
    tokens_out: int = Field(ge=0)
    latency_ms: float = Field(ge=0)


class ProviderError(Exception):
    """Le modèle n'a pas pu répondre, même après les reprises.

    `kind` dit pourquoi, pour le journal des appels : "rate_limit", "timeout",
    "connection", "auth", "config", "refusal", "empty" ou "api_error".
    """

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(f"{kind}: {message}")
        self.kind = kind
