"""Coût des appels aux modèles et journal des appels (RFC 003, équipe B).

- `call_cost` : prix d'un appel, d'après `gateway/pricing.toml`.
- `CallLog` : une ligne JSON par appel au modèle dans `logs/calls.jsonl`
  (chemin réglable par la variable `SOCRATE_CALLS_LOG`).
- `session_cost` : coût total d'une session, juge de l'équipe C exclu.

Le journal ne doit jamais faire tomber /chat : une écriture impossible ou un
prix inconnu produit un avertissement, pas une exception.

Utilisation dans /chat, après chaque appel au modèle :

    log = CallLog()
    log.record(
        session_id=state.session_id, turn_index=3, profile="api",
        model=gen.model, tokens_in=gen.tokens_in, tokens_out=gen.tokens_out,
        latency_ms=gen.latency_ms, escalated=True,
    )
    session_cost(state.session_id).amount
"""

from __future__ import annotations

import logging
import os
import threading
import tomllib
from collections.abc import Iterator
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

logger = logging.getLogger(__name__)

PRICING_PATH = Path(__file__).with_name("pricing.toml")
DEFAULT_LOG_PATH = Path("logs/calls.jsonl")

Purpose = Literal["tutor", "judge"]
Profile = Literal["slm", "api"]


class Cost(BaseModel):
    """Consommation et montant, en USD (RFC 003)."""

    tokens_in: int = Field(default=0, ge=0)
    tokens_out: int = Field(default=0, ge=0)
    amount: float = Field(default=0.0, ge=0)


class Price(BaseModel):
    """Prix d'un modèle, en USD par million de tokens."""

    input: float = Field(ge=0)
    output: float = Field(ge=0)


class CallRecord(BaseModel):
    """Une ligne du journal : un appel au modèle (RFC 003, section 3)."""

    ts: str
    session_id: str = Field(min_length=1)
    turn_index: int = Field(ge=0)
    purpose: Purpose = "tutor"
    profile: Profile
    model: str
    escalated: bool = False
    regenerated: bool = False
    latency_ms: float = Field(default=0.0, ge=0)
    tokens_in: int = Field(default=0, ge=0)
    tokens_out: int = Field(default=0, ge=0)
    cost: float = Field(default=0.0, ge=0)
    error: str | None = None


@lru_cache(maxsize=8)
def load_pricing(path: Path = PRICING_PATH) -> dict[str, Price]:
    """Lit le fichier des prix : nom du modèle -> prix."""
    with open(path, "rb") as f:
        data = tomllib.load(f)
    return {name: Price(**price) for name, price in data.get("models", {}).items()}


def call_cost(
    model: str,
    tokens_in: int,
    tokens_out: int,
    profile: Profile = "api",
    pricing: dict[str, Price] | None = None,
) -> float:
    """Montant d'un appel en USD. Un modèle local coûte 0 ; un prix inconnu aussi, avec
    un avertissement."""
    if profile == "slm":
        return 0.0
    prices = load_pricing() if pricing is None else pricing
    price = prices.get(model)
    if price is None:
        logger.warning(
            "prix inconnu pour le modèle %r : ajoutez-le dans gateway/pricing.toml", model
        )
        return 0.0
    return (tokens_in * price.input + tokens_out * price.output) / 1_000_000


def default_log_path() -> Path:
    return Path(os.environ.get("SOCRATE_CALLS_LOG") or DEFAULT_LOG_PATH)


class CallLog:
    """Journal des appels, au format JSON Lines."""

    def __init__(self, path: Path | str | None = None, pricing: dict[str, Price] | None = None):
        self.path = Path(path) if path is not None else default_log_path()
        self._pricing = pricing
        self._lock = threading.Lock()

    def record(
        self,
        *,
        session_id: str,
        turn_index: int,
        profile: Profile,
        model: str,
        tokens_in: int = 0,
        tokens_out: int = 0,
        latency_ms: float = 0.0,
        purpose: Purpose = "tutor",
        escalated: bool = False,
        regenerated: bool = False,
        error: str | None = None,
    ) -> CallRecord:
        """Calcule le coût de l'appel, l'ajoute au journal et renvoie la ligne écrite."""
        entry = CallRecord(
            ts=datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            session_id=session_id,
            turn_index=turn_index,
            purpose=purpose,
            profile=profile,
            model=model,
            escalated=escalated,
            regenerated=regenerated,
            latency_ms=latency_ms,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            cost=call_cost(model, tokens_in, tokens_out, profile, self._pricing),
            error=error,
        )
        line = entry.model_dump_json() + "\n"
        try:
            with self._lock:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with open(self.path, "a", encoding="utf-8") as f:
                    f.write(line)
        except OSError as e:
            logger.warning("journal des appels impossible à écrire (%s) : %s", self.path, e)
        return entry

    def records(self, session_id: str | None = None) -> Iterator[CallRecord]:
        """Relit le journal, éventuellement pour une seule session. Les lignes
        illisibles sont ignorées avec un avertissement."""
        if not self.path.exists():
            return
        with open(self.path, encoding="utf-8") as f:
            for number, line in enumerate(f, start=1):
                if not line.strip():
                    continue
                try:
                    entry = CallRecord.model_validate_json(line)
                except ValidationError:
                    logger.warning("ligne %d illisible dans %s, ignorée", number, self.path)
                    continue
                if session_id is None or entry.session_id == session_id:
                    yield entry


def session_cost(session_id: str, log: CallLog | None = None) -> Cost:
    """Coût d'une session : appels du tuteur, régénérations comprises, juge exclu."""
    log = log or CallLog()
    total = Cost()
    for entry in log.records(session_id):
        if entry.purpose != "tutor":
            continue
        total.tokens_in += entry.tokens_in
        total.tokens_out += entry.tokens_out
        total.amount += entry.cost
    return total
