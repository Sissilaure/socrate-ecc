"""Appel du modèle cloud, utilisé quand le routeur escalade vers l'API.

Le provider parle le protocole « chat completions » compatible OpenAI, que
proposent la plupart des fournisseurs (Google Gemini, Mistral, Groq, OpenRouter,
OpenAI, Ollama...). Changer de fournisseur revient à changer trois variables
d'environnement, sans toucher au code.

Les appels qui échouent sur une erreur 429, une erreur serveur (500, 502, 503,
504), un délai dépassé ou une coupure réseau sont refaits, avec une attente
croissante. L'échec final devient une `ProviderError`, pour que /chat puisse se
replier.

Configuration par variables d'environnement (voir .env.example) :
    LLM_API_BASE_URL          adresse de l'API compatible OpenAI (obligatoire)
    LLM_API_KEY               clé de l'API (jamais dans le dépôt)
    LLM_API_MODEL             modèle appelé (obligatoire, aucun modèle par défaut)
    LLM_API_TIMEOUT_S         délai maximal d'un appel, en secondes (défaut : 60)
    LLM_API_MAX_RETRIES       nombre de reprises après un échec (défaut : 3)
    LLM_API_MAX_TOKENS        plafond de tokens en sortie (défaut : 2000)
    LLM_API_REASONING_EFFORT  niveau de réflexion du modèle, par exemple "none"
                              ou "low" (facultatif, envoyé seulement s'il est fixé)
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from typing import Any

import httpx

from gateway.generation import Generation, ProviderError

# Plafond de tokens en sortie. Une question socratique tient en quelques phrases ;
# la marge couvre la réflexion éventuelle du modèle sans laisser filer le coût.
DEFAULT_MAX_TOKENS = 2000
DEFAULT_TIMEOUT_S = 60.0
DEFAULT_MAX_RETRIES = 3
# Codes HTTP pour lesquels un nouvel essai a des chances de réussir.
RETRY_STATUS = {429, 500, 502, 503, 504}
# Attente maximale entre deux essais, en secondes.
MAX_BACKOFF_S = 8.0


class ApiProvider:
    """Provider cloud : `generate(prompt) -> Generation`."""

    def __init__(
        self,
        client: httpx.Client | None = None,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        max_tokens: int | None = None,
        timeout_s: float | None = None,
        max_retries: int | None = None,
        reasoning_effort: str | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        env = os.environ.get
        self.base_url = (base_url or env("LLM_API_BASE_URL") or "").rstrip("/")
        self.api_key = api_key or env("LLM_API_KEY") or ""
        self.model = model or env("LLM_API_MODEL") or None
        self.max_tokens = max_tokens or int(env("LLM_API_MAX_TOKENS", DEFAULT_MAX_TOKENS))
        self.max_retries = (
            max_retries
            if max_retries is not None
            else int(env("LLM_API_MAX_RETRIES", DEFAULT_MAX_RETRIES))
        )
        self.reasoning_effort = reasoning_effort or env("LLM_API_REASONING_EFFORT") or None
        timeout = timeout_s or float(env("LLM_API_TIMEOUT_S", DEFAULT_TIMEOUT_S))
        self.client = client or httpx.Client(timeout=timeout)
        self._sleep = sleep

    def generate(self, prompt: str) -> Generation:
        if not self.base_url:
            raise ProviderError("config", "LLM_API_BASE_URL n'est pas défini")
        if not self.model:
            raise ProviderError("config", "LLM_API_MODEL n'est pas défini")

        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        if self.reasoning_effort:
            payload["reasoning_effort"] = self.reasoning_effort

        start = time.perf_counter()
        data = self._post_with_retries(payload)
        latency_ms = (time.perf_counter() - start) * 1000
        return self._to_generation(data, latency_ms)

    def _post_with_retries(self, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url}/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        for attempt in range(self.max_retries + 1):
            last_try = attempt == self.max_retries
            try:
                response = self.client.post(url, json=payload, headers=headers)
            except httpx.TimeoutException as e:
                if last_try:
                    raise ProviderError("timeout", str(e) or "délai dépassé") from e
                self._sleep(_backoff(attempt))
                continue
            except httpx.TransportError as e:
                if last_try:
                    raise ProviderError("connection", str(e) or "connexion impossible") from e
                self._sleep(_backoff(attempt))
                continue

            if response.status_code == 200:
                return response.json()
            if response.status_code in RETRY_STATUS and not last_try:
                self._sleep(_backoff(attempt, response.headers.get("retry-after")))
                continue
            raise _status_error(response)
        raise AssertionError("inatteignable")  # pragma: no cover

    def _to_generation(self, data: dict[str, Any], latency_ms: float) -> Generation:
        try:
            choice = data["choices"][0]
        except (KeyError, IndexError, TypeError) as e:
            raise ProviderError("api_error", "réponse sans « choices »") from e
        finish_reason = choice.get("finish_reason")
        if finish_reason == "content_filter":
            raise ProviderError("refusal", "le modèle a refusé de répondre")
        text = (choice.get("message") or {}).get("content") or ""
        text = text.strip()
        if not text:
            raise ProviderError("empty", f"aucun texte (finish_reason={finish_reason})")

        usage = data.get("usage") or {}
        tokens_in = usage.get("prompt_tokens") or 0
        completion = usage.get("completion_tokens") or 0
        total = usage.get("total_tokens") or 0
        # Certains fournisseurs (Gemini) ne comptent pas la réflexion du modèle dans
        # completion_tokens, mais la facturent : elle apparaît dans total_tokens.
        tokens_out = max(completion, total - tokens_in)
        return Generation(
            text=text,
            model=data.get("model") or self.model,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=latency_ms,
        )


def _backoff(attempt: int, retry_after: str | None = None) -> float:
    """Attente avant le prochain essai : `Retry-After` s'il est donné, sinon 1 s, 2 s, 4 s..."""
    if retry_after:
        try:
            return min(float(retry_after), MAX_BACKOFF_S)
        except ValueError:
            pass
    return min(2.0**attempt, MAX_BACKOFF_S)


def _error_message(response: httpx.Response) -> str:
    """Message d'erreur du fournisseur. Gemini renvoie parfois une liste d'erreurs."""
    try:
        body = response.json()
    except ValueError:
        return response.text[:200]
    if isinstance(body, list) and body:
        body = body[0]
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict):
            return str(error.get("message", error))
        if error:
            return str(error)
    return str(body)[:200]


def _status_error(response: httpx.Response) -> ProviderError:
    status = response.status_code
    message = _error_message(response)
    if status == 429:
        kind = "rate_limit"
    elif status in (401, 403) or (status == 400 and "api key" in message.lower()):
        kind = "auth"
    else:
        kind = "api_error"
    return ProviderError(kind, f"HTTP {status}: {message}")
