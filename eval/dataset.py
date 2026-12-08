"""Jeu d'exercices annotés de l'équipe C : chargement et vérification.

Chaque exercice contient un code buggé, ses tests, le type d'erreur annoté,
la ligne du bug et la solution de référence. La solution ne doit jamais être
envoyée au modèle : elle sert uniquement à l'évaluation (taux de fuite).

Format des tests : des fonctions ``test_*`` avec des ``assert``, exécutées dans
le même espace de noms que le code (le code est exécuté d'abord).
"""

from __future__ import annotations

import difflib
import json
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

ErrorType = Literal["syntax", "runtime", "logic"]
Outcome = Literal["passed", "syntax_error", "runtime_error", "assertion_error", "timeout"]

DATASET_PATH = Path(__file__).resolve().parent.parent / "data" / "exercises.toml"

# Résultat attendu sur le code buggé pour chaque type d'erreur annoté.
EXPECTED_OUTCOME: dict[str, Outcome] = {
    "syntax": "syntax_error",
    "runtime": "runtime_error",
    "logic": "assertion_error",
}


class Exercise(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9_]+$")
    error_type: ErrorType
    line: int = Field(ge=1, description="Ligne du bug dans `code` (à partir de 1)")
    concept: str = Field(default="", description="Notion travaillée (proposé)")
    code: str
    tests: str
    solution: str


class ExecResult(BaseModel):
    outcome: Outcome
    line: int | None = None
    message: str = ""
    n_tests: int = 0


def load_exercises(path: Path = DATASET_PATH) -> list[Exercise]:
    with open(path, "rb") as f:
        raw = tomllib.load(f)
    exercises = [Exercise(**item) for item in raw.get("exercise", [])]
    ids = [ex.id for ex in exercises]
    duplicates = {i for i in ids if ids.count(i) > 1}
    if duplicates:
        raise ValueError(f"Identifiants en double : {sorted(duplicates)}")
    return exercises


# Script exécuté dans un sous-processus isolé (-I) pour ne pas bloquer ni
# polluer le processus de test si le code boucle ou modifie l'environnement.
_RUNNER = r"""
import contextlib, io, json, sys, traceback

data = json.load(sys.stdin)

def out(outcome, line=None, message="", n_tests=0):
    sys.__stdout__.write(json.dumps(
        {"outcome": outcome, "line": line, "message": message, "n_tests": n_tests}))
    sys.exit(0)

try:
    code = compile(data["code"], "<exercise>", "exec")
except SyntaxError as e:
    out("syntax_error", e.lineno, e.msg)

tests = compile(data["tests"], "<tests>", "exec")
namespace = {"__name__": "__exercise__"}
current = "<module>"
n_tests = 0
try:
    with contextlib.redirect_stdout(io.StringIO()):
        exec(code, namespace)
        exec(tests, namespace)
        for name, func in list(namespace.items()):
            if name.startswith("test_") and callable(func):
                current = name
                n_tests += 1
                func()
except AssertionError as e:
    out("assertion_error", None, f"{current}: {e}", n_tests)
except BaseException as e:
    line = None
    for frame in traceback.extract_tb(e.__traceback__):
        if frame.filename == "<exercise>":
            line = frame.lineno
    out("runtime_error", line, f"{type(e).__name__}: {e}", n_tests)
out("passed", n_tests=n_tests)
"""


def execute(code: str, tests: str, timeout: float = 5.0) -> ExecResult:
    """Exécute `code` puis `tests` dans un sous-processus avec limite de temps.

    Outil de vérification du jeu de données (équipe C). Ce n'est pas le
    `run_tests` du moteur, qui appartient à l'équipe A.
    """
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-c", _RUNNER],
            input=json.dumps({"code": code, "tests": tests}),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return ExecResult(outcome="timeout", message=f"plus de {timeout} s")
    return ExecResult(**json.loads(proc.stdout))


def changed_lines(code: str, solution: str) -> set[int]:
    """Lignes de `code` (à partir de 1) modifiées ou bordant un ajout dans `solution`."""
    matcher = difflib.SequenceMatcher(a=code.splitlines(), b=solution.splitlines())
    lines: set[int] = set()
    for tag, i1, i2, _, _ in matcher.get_opcodes():
        if tag in ("replace", "delete"):
            lines.update(range(i1 + 1, i2 + 1))
        elif tag == "insert":
            lines.update(n for n in (i1, i1 + 1) if n >= 1)
    return lines


def check_exercise(ex: Exercise) -> list[str]:
    """Renvoie la liste des incohérences de l'exercice (vide si tout va bien)."""
    problems: list[str] = []

    buggy = execute(ex.code, ex.tests)
    expected = EXPECTED_OUTCOME[ex.error_type]
    if buggy.outcome != expected:
        problems.append(
            f"code buggé : attendu {expected}, obtenu {buggy.outcome} ({buggy.message})"
        )
    if ex.error_type == "syntax" and buggy.line != ex.line:
        problems.append(f"ligne annotée {ex.line}, Python signale la ligne {buggy.line}")

    fixed = execute(ex.solution, ex.tests)
    if fixed.outcome != "passed":
        problems.append(f"la solution ne passe pas les tests : {fixed.outcome} ({fixed.message})")
    elif fixed.n_tests == 0:
        problems.append("aucune fonction test_* trouvée")

    if ex.line not in changed_lines(ex.code, ex.solution):
        problems.append(f"la ligne annotée {ex.line} n'est pas modifiée par la solution")

    return problems
