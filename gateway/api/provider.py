"""Appel du modèle cloud, utilisé quand le routeur escalade vers l'API.

Le client est celui du SDK officiel d'Anthropic. Il refait lui-même les appels
qui échouent sur une erreur 429, un délai dépassé ou une erreur serveur
(`max_retries`) : ce module n'ajoute pas de boucle de reprise, il transforme
l'échec final en `ProviderError` pour que /chat puisse se replier.

Configuration par variables d'environnement (voir .env.example) :
    LLM_API_KEY          clé de l'API (jamais dans le dépôt)
    LLM_API_MODEL        modèle appelé (obligatoire, aucun modèle par défaut)
    LLM_API_TIMEOUT_S    délai maximal d'un appel, en secondes
    LLM_API_MAX_TOKENS   plafond de tokens en sortie (défaut : 2000)
    LLM_API_MAX_RETRIES  nombre de reprises du SDK
"""

from __future__ import annotations

import os
import time
from typing import Any

import anthropic

from gateway.generation import Generation, ProviderError

# Plafond de tokens en sortie. Une question socratique tient en quelques phrases ;
# la marge couvre la réflexion éventuelle du modèle sans laisser filer le coût.
# Réglable par LLM_API_MAX_TOKENS.
DEFAULT_MAX_TOKENS = 2000
# Si le modèle refuse une demande, l'API la relance sur un autre modèle.
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class ApiProvider:
    """Provider cloud : `generate(prompt) -> Generation`."""

    def __init__(
        self,
        client: Any | None = None,
        model: str | None = None,
        max_tokens: int | None = None,
        timeout_s: float | None = None,
        max_retries: int | None = None,
    ) -> None:
        self.model = model or os.environ.get("LLM_API_MODEL") or None
        self.max_tokens = max_tokens or int(
            os.environ.get("LLM_API_MAX_TOKENS", str(DEFAULT_MAX_TOKENS))
        )
        if client is None:
            client = anthropic.Anthropic(
                api_key=os.environ.get("LLM_API_KEY") or None,
                timeout=timeout_s or float(os.environ.get("LLM_API_TIMEOUT_S", "60")),
                max_retries=(
                    max_retries
                    if max_retries is not None
                    else int(os.environ.get("LLM_API_MAX_RETRIES", "3"))
                ),
            )
        self.client = client

    def generate(self, prompt: str) -> Generation:
        if not self.model:
            raise ProviderError("config", "LLM_API_MODEL n'est pas défini")
        start = time.perf_counter()
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=[{"role": "user", "content": prompt}],
                betas=[FALLBACK_BETA],
                fallbacks="default",
            )
        except anthropic.RateLimitError as e:
            raise ProviderError("rate_limit", str(e)) from e
        except anthropic.APITimeoutError as e:
            raise ProviderError("timeout", str(e)) from e
        except anthropic.APIConnectionError as e:
            raise ProviderError("connection", str(e)) from e
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as e:
            raise ProviderError("auth", str(e)) from e
        except anthropic.APIStatusError as e:
            raise ProviderError("api_error", f"HTTP {e.status_code}: {e.message}") from e
        latency_ms = (time.perf_counter() - start) * 1000

        if response.stop_reason == "refusal":
            raise ProviderError("refusal", "le modèle a refusé de répondre")
        text = "".join(b.text for b in response.content if b.type == "text").strip()
        if not text:
            raise ProviderError("empty", f"aucun texte (stop_reason={response.stop_reason})")

        usage = response.usage
        return Generation(
            text=text,
            model=response.model,
            tokens_in=usage.input_tokens
            + (usage.cache_creation_input_tokens or 0)
            + (usage.cache_read_input_tokens or 0),
            tokens_out=usage.output_tokens,
            latency_ms=latency_ms,
        )
