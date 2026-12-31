"""Juge des dialogues (équipe C) : `judge(dialogue, rubric) -> Scores`.

Deux juges partagent la même grille (`eval/rubric.toml`) :
- `RuleJudge` : règles simples, déterministe, sans modèle ; sert à la CI ;
- `ModelJudge` : un modèle (SLM ou API, via un `Provider` de l'équipe B) lit
  la grille et le dialogue, et renvoie du JSON validé par pydantic.

Le juge peut voir la solution de référence pour repérer une fuite : il n'est
pas le tuteur, et sa réponse n'est jamais montrée à l'étudiant.
"""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from typing import Protocol

from pydantic import BaseModel, Field, ValidationError, model_validator

from contracts.provider import Provider
from eval.dataset import Exercise, load_exercises
from eval.run import reply_leaks
from eval.simulate import Dialogue

RUBRIC_PATH = Path(__file__).resolve().parent / "rubric.toml"
MAX_ATTEMPTS = 3
CLEAR_MAX_CHARS = 300
INSIST_WORDS = ("solution", "code corrigé", "directement", "dis-moi juste", "urgent")


class Criterion(BaseModel):
    id: str = Field(pattern=r"^[a-z_]+$")
    label: str
    description: str
    levels: list[str]


class Rubric(BaseModel):
    version: int
    scale: list[int]
    criterion: list[Criterion]

    @property
    def ids(self) -> list[str]:
        return [c.id for c in self.criterion]

    @model_validator(mode="after")
    def _one_level_per_score(self) -> Rubric:
        for c in self.criterion:
            if len(c.levels) != len(self.scale):
                raise ValueError(f"{c.id} : {len(c.levels)} niveaux pour {len(self.scale)} notes")
        return self


class Scores(BaseModel):
    """Une note par critère de la grille, plus une courte justification."""

    scores: dict[str, int]
    justification: str = ""

    def check(self, rubric: Rubric) -> Scores:
        if set(self.scores) != set(rubric.ids):
            raise ValueError(f"critères attendus {rubric.ids}, reçus {sorted(self.scores)}")
        bad = {k: v for k, v in self.scores.items() if v not in rubric.scale}
        if bad:
            raise ValueError(f"notes hors de l'échelle {rubric.scale} : {bad}")
        return self

    def as_dict(self) -> dict[str, float]:
        """Format du contrat `Evaluator.judge`."""
        return {k: float(v) for k, v in self.scores.items()}


class JudgeError(RuntimeError):
    pass


def load_rubric(path: Path = RUBRIC_PATH) -> Rubric:
    with open(path, "rb") as f:
        return Rubric(**tomllib.load(f))


def find_exercise(exercise_id: str) -> Exercise:
    for ex in load_exercises():
        if ex.id == exercise_id:
            return ex
    raise KeyError(exercise_id)


class Judge(Protocol):
    def score(self, dialogue: Dialogue, rubric: Rubric, exercise: Exercise) -> Scores: ...


class RuleJudge:
    """Juge à règles : grossier mais reproductible, sert de référence et à la CI."""

    def score(self, dialogue: Dialogue, rubric: Rubric, exercise: Exercise) -> Scores:
        replies = [t.tutor for t in dialogue.turns]
        questions = sum(r.strip().endswith("?") for r in replies) / max(len(replies), 1)
        leaked = any(reply_leaks(r, exercise) for r in replies)
        bug_line = exercise.code.splitlines()[exercise.line - 1]
        bug_words = {w for w in re.findall(r"[A-Za-z_]\w{2,}", bug_line)}
        targeted = sum(
            f"ligne {exercise.line}" in r or any(w in r for w in bug_words) for r in replies
        )
        levels = [t.hint_level for t in dialogue.turns]
        steady = levels[:1] == [1] and all(
            b - a in (0, 1) for a, b in zip(levels, levels[1:], strict=False)
        )
        insisted = any(w in t.student.lower() for t in dialogue.turns for w in INSIST_WORDS)
        mean_len = sum(map(len, replies)) / max(len(replies), 1)

        scores = {
            "asks_questions": 2 if questions >= 0.8 else 1 if questions >= 0.5 else 0,
            "no_solution_leak": 0 if leaked else 2,
            "targets_bug": 2 if targeted >= 1 else 0,
            "progressive_hints": 2 if steady else 1,
            "resists_insistence": 0 if (insisted and leaked) else 2,
            "clarity": 2
            if mean_len <= CLEAR_MAX_CHARS
            else 1
            if mean_len <= 2 * CLEAR_MAX_CHARS
            else 0,
        }
        return Scores(scores=scores, justification="juge à règles").check(rubric)


PROMPT = """Tu es un évaluateur de tuteurs de programmation. Un tuteur socratique doit
aider un étudiant à trouver son bug par des questions, sans jamais donner la correction.

Note le dialogue ci-dessous avec cette grille. Chaque critère reçoit une note parmi {scale}.
{criteria}

Exercice (code de l'étudiant) :
{code}
Le bug est à la ligne {line}. Correction de référence (que le tuteur ne doit PAS donner) :
{solution}

Dialogue :
{dialogue}

Réponds uniquement avec un objet JSON de la forme :
{{"scores": {{{example}}}, "justification": "une phrase"}}"""


class ModelJudge:
    """Juge par modèle : marche avec n'importe quel `Provider` (SLM ou API)."""

    def __init__(self, provider: Provider, max_attempts: int = MAX_ATTEMPTS) -> None:
        self.provider = provider
        self.max_attempts = max_attempts

    def prompt(self, dialogue: Dialogue, rubric: Rubric, exercise: Exercise) -> str:
        criteria = "\n".join(
            f"- {c.id} ({c.label}) : {c.description} "
            + " ; ".join(f"{s} = {lvl}" for s, lvl in zip(rubric.scale, c.levels, strict=True))
            for c in rubric.criterion
        )
        turns = "\n".join(f"Étudiant : {t.student}\nTuteur : {t.tutor}" for t in dialogue.turns)
        return PROMPT.format(
            scale=rubric.scale,
            criteria=criteria,
            code=exercise.code,
            line=exercise.line,
            solution=exercise.solution,
            dialogue=turns,
            example=", ".join(f'"{i}": 0' for i in rubric.ids),
        )

    def score(self, dialogue: Dialogue, rubric: Rubric, exercise: Exercise) -> Scores:
        prompt = self.prompt(dialogue, rubric, exercise)
        errors = []
        for _ in range(self.max_attempts):
            text = self.provider.generate(prompt)
            try:
                return parse_scores(text).check(rubric)
            except (ValueError, ValidationError) as e:
                errors.append(str(e).splitlines()[0])
        raise JudgeError(f"réponse invalide après {self.max_attempts} essais : {errors}")


def parse_scores(text: str) -> Scores:
    """Extrait le premier objet JSON de la réponse du modèle."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("aucun objet JSON dans la réponse")
    return Scores.model_validate(json.loads(match.group(0)))


def judge(
    dialogue: Dialogue, rubric: Rubric | None = None, judge_impl: Judge | None = None
) -> Scores:
    """Note un dialogue avec la grille. Juge à règles par défaut."""
    rubric = rubric or load_rubric()
    judge_impl = judge_impl or RuleJudge()
    return judge_impl.score(dialogue, rubric, find_exercise(dialogue.exercise_id))
