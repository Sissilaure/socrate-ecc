"""Service web de SOCRATE (équipe B).

Version v0.1 : /chat répond avec le FakeProvider et des sessions en mémoire.
Le service complet (sessions SQLite, moteur de l'équipe A, routeur, journal des
coûts) remplacera ce squelette sans changer le format de /chat (contracts/chat.py).

Lancer en local :  uvicorn gateway.main:app --reload
"""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from contracts.chat import ChatRequest, ChatResponse
from contracts.fake_provider import FakeProvider
from contracts.provider import Provider

APP_DIR = Path(__file__).resolve().parent.parent / "app"

app = FastAPI(title="SOCRATE", version="0.1.0")
provider: Provider = FakeProvider()
sessions: dict[str, list[str]] = {}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    session_id = request.session_id or uuid.uuid4().hex
    history = sessions.setdefault(session_id, [])
    history.append(request.message)

    prompt = f"{request.code}\n\n{request.test}\n\n{request.message}"
    reply = provider.generate(prompt)

    return ChatResponse(session_id=session_id, reply=reply, hint_level=1, solved=False)


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(APP_DIR / "index.html")
