"""Service SOCRATE : contrat HTTP, sessions persistantes et moteur socratique."""

from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from contracts.chat import ChatRequest, ChatResponse
from contracts.fake_provider import FakeProvider
from contracts.provider import Provider
from contracts.types import Message, State
from engine.engine import SocraticEngine
from gateway.router.escalation import FINAL_HINT, RoutingState, should_escalate
from gateway.slm.ollama_provider import OllamaProvider
from gateway.storage import SessionStore

APP_DIR = Path(__file__).resolve().parent.parent / "app"


def create_app(store=None, slm_provider: Provider | None = None,
               api_provider: Provider | None = None, engine_factory=SocraticEngine):
    app = FastAPI(title="SOCRATE", version="0.1.0")
    if store is None:
        store = SessionStore(os.getenv(
            "SOCRATE_DB_PATH", str(Path.home() / ".socrate" / "sessions.sqlite3")
        ))
    if slm_provider is None:
        slm_provider = (OllamaProvider() if os.getenv("SOCRATE_PROVIDER") == "ollama"
                        else FakeProvider())

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/chat", response_model=ChatResponse)
    def chat(request: ChatRequest) -> ChatResponse:
        session_id = request.session_id or uuid.uuid4().hex
        saved = store.load(session_id)
        if saved is None:
            state, routing, revision = State(session_id=session_id), RoutingState(), 0
        else:
            state, routing, revision = saved

        # Choix avant l'appel : uniquement à partir des résultats du tour précédent.
        # Une session déjà passée au cloud y reste.
        use_api = routing.provider == "api" or should_escalate(state, routing)
        provider = api_provider if use_api else slm_provider
        if provider is None:
            raise HTTPException(503, "API provider not configured")

        state.code, state.tests = request.code, request.test
        previous_level = state.hint_level
        try:
            turn = engine_factory(provider).respond(state, request.message)
        except Exception as exc:
            raise HTTPException(502, "Engine or provider unavailable") from exc

        report = turn.test_report
        failures = routing.failed_attempts_after_final_hint
        # Un échec au niveau 4 compte seulement après qu'un indice 4 a été donné.
        # Sans nouveau rapport fiable, aucune nouvelle tentative n'est comptée.
        if report is None or report.passed or previous_level < FINAL_HINT:
            failures = 0
        else:
            failures += 1

        state.hint_level = turn.hint_level
        state.attempts += 1
        state.last_test_report = report
        state.messages.extend([
            Message(role="student", content=request.message),
            Message(role="tutor", content=turn.question),
        ])
        updated = RoutingState("api" if use_api else "slm", failures)
        if not store.save(state, updated, revision):
            raise HTTPException(409, "Session changed; retry the request")

        return ChatResponse(session_id=session_id, reply=turn.question,
                            hint_level=turn.hint_level,
                            solved=report.passed if report is not None else False)

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(APP_DIR / "index.html")

    return app


app = create_app()
