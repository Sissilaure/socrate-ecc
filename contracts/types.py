"""Types échangés entre les équipes. Version provisoire : voir docs/rfc/001-types.md."""

from typing import Literal

from pydantic import BaseModel, Field

ModelProfile = Literal["slm", "api"]
ErrorType = Literal["syntax", "runtime", "logic"]


class Message(BaseModel):
    role: Literal["student", "tutor"]
    content: str


class TestReport(BaseModel):
    __test__ = False  # empêche pytest de collecter cette classe

    passed: bool
    n_passed: int = Field(ge=0)
    n_failed: int = Field(ge=0)
    failing_tests: list[str] = Field(default_factory=list)
    error_output: str = ""
    timed_out: bool = False
    duration_s: float = Field(default=0.0, ge=0)


class ErrorReport(BaseModel):
    error_type: ErrorType
    line: int | None = None
    message: str


class State(BaseModel):
    session_id: str = Field(min_length=1)
    code: str = ""
    tests: str = ""
    messages: list[Message] = Field(default_factory=list)
    hint_level: int = Field(default=1, ge=1, le=4)
    attempts: int = Field(default=0, ge=0)
    insistence_count: int = Field(default=0, ge=0)
    last_test_report: TestReport | None = None


class Turn(BaseModel):
    question: str
    hint_level: int = Field(ge=1, le=4)
    test_report: TestReport | None = None
    error_report: ErrorReport | None = None
    leak_score: float = Field(default=0.0, ge=0, le=1)
    regenerated: bool = False
