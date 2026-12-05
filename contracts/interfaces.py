from typing import Protocol

from contracts.schemas import ChatMessage, ChatRequest, ChatResponse


class Engine(Protocol):
    def respond(
        self, request: ChatRequest, history: list[ChatMessage]
    ) -> ChatResponse: ...


class Evaluator(Protocol):
    def judge(self, dialogue: list[ChatMessage], rubric: str) -> float: ...