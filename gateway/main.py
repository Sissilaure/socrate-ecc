"""SOCRATE /chat prototype, based on the known Provider/FakeProvider contract.

IMPORTANT: request/response payloads are provisional until staff /chat JSON contract arrives.
The Team A engine and its TestReport are not yet wired in.
"""
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from gateway.storage import SessionStore
from gateway.router.escalation import RoutingState, should_escalate
from contracts.provider import Message
from contracts.fake_provider import FakeProvider


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    session_id: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    response: str
    model: str
    latency_ms: float


class RoutingUpdate(BaseModel):
    hint_level: int = Field(ge=1, le=4)
    failed_attempts_after_final_hint: int = Field(ge=0)
    tests_passing: bool


def create_app(store: SessionStore | None = None, slm_provider=None, api_provider=None) -> FastAPI:
    app = FastAPI(title="SOCRATE Team B Gateway")
    app.state.store = store or SessionStore(os.getenv("SOCRATE_DB_PATH", "gateway/socrate.sqlite3"))
    app.state.slm_provider = slm_provider or FakeProvider()
    app.state.api_provider = api_provider  # Must be supplied by Alfred; no fake cloud fallback.

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/chat", response_model=ChatResponse)
    def chat(request: ChatRequest):
        session_id = request.session_id or app.state.store.create_session()
        session = app.state.store.get_session(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Unknown session_id")
        state = RoutingState(
            hint_level=session["hint_level"],
            failed_attempts_after_final_hint=session["failed_attempts"],
            tests_passing=bool(session["tests_passing"]),
            provider=session["provider"],
        )
        use_api = should_escalate(state)
        provider = app.state.api_provider if use_api else app.state.slm_provider
        if provider is None:
            raise HTTPException(status_code=503, detail="API provider not yet configured")

        # Save only after model generation succeeded; failed API calls do not alter history.
        past_messages = app.state.store.get_messages(session_id)
        messages = [Message(role=m["role"], content=m["content"]) for m in past_messages]
        messages.append(Message(role="user", content=request.message))
        try:
            reply = provider.generate(messages)
        except Exception as exc:
            raise HTTPException(status_code=502, detail="Provider temporarily unavailable") from exc
        app.state.store.add_message(session_id, "user", request.message)
        app.state.store.add_message(session_id, "assistant", reply.text,
                                    model=reply.model, latency_ms=reply.latency_ms)
        if use_api and session["provider"] != "api":
            app.state.store.update_state(
                session_id, hint_level=state.hint_level,
                failed_attempts=state.failed_attempts_after_final_hint,
                tests_passing=state.tests_passing, provider="api")
        return ChatResponse(session_id=session_id, response=reply.text,
                            model=reply.model, latency_ms=reply.latency_ms)

    @app.get("/sessions/{session_id}")
    def get_session(session_id: str):
        session = app.state.store.get_session(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Unknown session_id")
        return {"session": session, "messages": app.state.store.get_messages(session_id)}

    @app.patch("/sessions/{session_id}/routing")
    def update_routing(session_id: str, update: RoutingUpdate):
        """Temporary test hook; replace with Team A's trusted TestReport integration.

        Never expose this unchecked endpoint in a public deployment.
        """
        session = app.state.store.get_session(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Unknown session_id")
        app.state.store.update_state(session_id,
            hint_level=update.hint_level,
            failed_attempts=update.failed_attempts_after_final_hint,
            tests_passing=update.tests_passing,
            provider=session["provider"])
        return {"session_id": session_id, "should_escalate": should_escalate(RoutingState(
            hint_level=update.hint_level,
            failed_attempts_after_final_hint=update.failed_attempts_after_final_hint,
            tests_passing=update.tests_passing,
            provider=session["provider"]))}

    return app


app = create_app()
