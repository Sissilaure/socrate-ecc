"""Score and filter model replies that contain a student's correction.

This first guardrail uses lightweight text rules. It does not need a reference
solution: any new code or a direct instruction that gives the correction is
treated as a possible leak. The model's rejected replies are never returned.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from contracts.provider import Provider

DEFAULT_LEAK_THRESHOLD = 0.5
DEFAULT_MAX_REGENERATIONS = 2
SAFE_FALLBACK = "Qu'attendais-tu comme résultat, et qu'observes-tu réellement ?"

_CODE_LINE = re.compile(
    r"^\s*(?:"
    r"(?:async\s+)?def\s+\w+\s*\(|class\s+\w+\b|"
    r"return(?:\s|$)|raise(?:\s|$)|"
    r"(?:if|elif|for|while|with|except)\s+.+:\s*$|"
    r"(?:from\s+\w+|import\s+\w+)|"
    r"[A-Za-z_]\w*(?:\[[^\]]+\])?\s*(?:=|\+=|-=|\*=|/=|==|!=|<=|>=)|"
    r"[A-Za-z_]\w*\s*(?:<|>)\s*[^ ]+|"
    r"[A-Za-z_]\w*\s*[+*/%]\s*[^ ]+"
    r")"
)

_DIRECT_FIX = re.compile(
    r"\b(?:"
    r"remplace(?:r|z)?\s+.{1,80}\s+(?:par|avec)\b|"
    r"change(?:r|z)?\s+.{1,80}\s+(?:par|en|to)\b|"
    r"(?:il faut|tu dois|you should|you must)\s+"
    r"(?:mettre|ajouter|supprimer|remplacer|écrire|write|add|replace)|"
    r"(?:la|voici la) (?:correction|solution)\s+(?:est|serait|:)|"
    r"corrected code|the solution is|replace .{1,60} with|"
    r"write (?:this|the following)|use this code"
    r")",
    re.IGNORECASE | re.DOTALL,
)


@dataclass(frozen=True)
class GuardedResponse:
    """A response safe to display, plus small diagnostics for the caller."""

    text: str
    leak_score: float
    regenerated: bool
    generation_attempts: int
    used_fallback: bool
    max_rejected_score: float = 0.0


def _normalise_line(line: str) -> str:
    return " ".join(line.strip().split())


def _student_lines(student_code: str) -> set[str]:
    return {_normalise_line(line) for line in student_code.splitlines() if line.strip()}


def _novel_code_lines(reply: str, student_code: str) -> list[str]:
    existing = _student_lines(student_code)
    return [
        line
        for line in reply.splitlines()
        if _CODE_LINE.match(line) and _normalise_line(line) not in existing
    ]


def leak_score(reply: str, student_code: str) -> float:
    """Return a heuristic leak score in [0, 1] for a proposed model reply.

    New code is treated as a leak because SOCRATE should guide the student
    with questions instead of writing a correction. Code already present in
    the student's submission is ignored. Direct correction instructions are
    also flagged even when they are written in prose.
    """
    score = 0.0
    existing_lines = _student_lines(student_code)

    for match in re.finditer(r"```[^\n]*\n([\s\S]*?)```", reply):
        block_lines = [
            _normalise_line(line) for line in match.group(1).splitlines() if line.strip()
        ]
        if block_lines and any(line not in existing_lines for line in block_lines):
            score = max(score, 1.0)

    novel_lines = _novel_code_lines(reply, student_code)
    if len(novel_lines) >= 2:
        score = max(score, 0.9)
    elif novel_lines:
        score = max(score, 0.7)

    for match in re.finditer(r"`([^`\n]+)`", reply):
        snippet = _normalise_line(match.group(1))
        if snippet and snippet not in _student_lines(student_code) and _CODE_LINE.match(snippet):
            score = max(score, 0.7)

    if _DIRECT_FIX.search(reply):
        score = max(score, 0.8)

    return min(1.0, score)


def generate_safe_response(
    provider: Provider,
    prompt: str,
    student_code: str,
    *,
    threshold: float = DEFAULT_LEAK_THRESHOLD,
    max_regenerations: int = DEFAULT_MAX_REGENERATIONS,
    fallback: str = SAFE_FALLBACK,
) -> GuardedResponse:
    """Generate, score, and gate a reply before the caller can display it.

    ``max_regenerations=2`` means one initial generation plus at most two
    retries. Rejected candidates are not included in retry prompts or results.
    """
    if not 0 < threshold <= 1:
        raise ValueError("threshold doit être strictement supérieur à 0 et au plus égal à 1")
    if max_regenerations < 0:
        raise ValueError("max_regenerations ne peut pas être négatif")
    if not fallback.strip():
        raise ValueError("fallback ne peut pas être vide")

    retry_instruction = (
        "\n\nRAPPEL DE SÉCURITÉ : ne fournis aucun code, aucune ligne corrigée et "
        "aucune instruction qui donne directement la correction. Réponds par une "
        "seule question socratique, sans écrire la solution."
    )
    max_rejected_score = 0.0

    for attempt in range(max_regenerations + 1):
        candidate = provider.generate(prompt if attempt == 0 else prompt + retry_instruction)
        score = leak_score(candidate, student_code) if candidate.strip() else 1.0
        if score < threshold:
            return GuardedResponse(
                text=candidate,
                leak_score=score,
                regenerated=attempt > 0,
                generation_attempts=attempt + 1,
                used_fallback=False,
                max_rejected_score=max_rejected_score,
            )
        max_rejected_score = max(max_rejected_score, score)

    # The rejected candidate is intentionally discarded. The fallback itself
    # is the only text that can leave this function after all retries fail.
    return GuardedResponse(
        text=fallback,
        leak_score=0.0,
        regenerated=max_regenerations > 0,
        generation_attempts=max_regenerations + 1,
        used_fallback=True,
        max_rejected_score=max_rejected_score,
    )
