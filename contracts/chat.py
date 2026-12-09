"""Format de l'endpoint /chat. Servi par l'équipe B."""

from pydantic import BaseModel


class ChatRequest(BaseModel):
    session_id: str | None = None
    code: str
    test: str
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    hint_level: int
    solved: bool
