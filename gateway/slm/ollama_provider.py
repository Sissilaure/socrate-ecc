"""Provider pour un modèle local servi par Ollama (équipe B)."""

from __future__ import annotations

import os

import httpx

DEFAULT_HOST = "http://localhost:11434"
DEFAULT_MODEL = "qwen3.5:2b-q4_K_M"


class OllamaProvider:
    """Appelle Ollama et renvoie uniquement la réponse finale.

    Le mode de réflexion (thinking) est désactivé : il ralentit beaucoup la
    réponse et son texte peut contenir la solution du bug.
    """

    def __init__(
        self,
        model: str | None = None,
        host: str | None = None,
        timeout: float = 120.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.model = model or os.getenv("OLLAMA_MODEL", DEFAULT_MODEL)
        self.host = (host or os.getenv("OLLAMA_HOST", DEFAULT_HOST)).rstrip("/")
        self._client = client or httpx.Client(timeout=timeout)

    def generate(self, prompt: str) -> str:
        response = self._client.post(
            f"{self.host}/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "think": False,
            },
        )
        response.raise_for_status()
        return response.json()["response"].strip()