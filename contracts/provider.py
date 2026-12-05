from dataclasses import dataclass
from typing import Protocol


@dataclass
class Message:
    role: str  # "system", "user" ou "assistant"
    content: str


@dataclass
class ModelReply:
    text: str
    model: str
    latency_ms: float
    input_tokens: int = 0
    output_tokens: int = 0


class Provider(Protocol):
    def generate(self, messages: list[Message]) -> ModelReply:
        """Reçoit la conversation et renvoie la réponse du modèle."""
        ...