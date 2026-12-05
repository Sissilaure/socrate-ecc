from typing import Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["student", "tutor"]
    content: str


class TestReport(BaseModel):
    passed: bool
    error_type: str | None = None
    output: str = ""


class ChatRequest(BaseModel):
    session_id: str
    message: str
    code: str
    test_code: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    hint_level: int = Field(ge=1, le=4)
    model: str
    test_report: TestReport | None = None