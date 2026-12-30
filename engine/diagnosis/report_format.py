"""Format des lignes de synthèse placées en tête de ``TestReport.error_output``.

``run_tests`` écrit ces lignes, ``classify_error`` les relit. Elles sont
placées AVANT les tracebacks : si ``error_output`` est tronqué à 2000
caractères, la synthèse reste intacte.

Formats :
    FAIL <nom_du_test> | <TypeException> | line=<n ou ->
    LOAD_ERROR | <TypeException> | line=<n ou ->

``line`` est la ligne dans le code de l'étudiant (solution.py), jamais dans
les tests. ``-`` veut dire qu'aucune ligne du code étudiant n'est en cause.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

STUDENT_FILE = "solution.py"
TESTS_FILE = "test_solution.py"

_SUMMARY_RE = re.compile(
    r"^(LOAD_ERROR|FAIL)(?: (\S+))? \| (\w+) \| line=(\d+|-)$", re.MULTILINE
)


@dataclass(frozen=True)
class Failure:
    kind: str  # "FAIL" ou "LOAD_ERROR"
    test_name: str | None
    exc_type: str
    line: int | None


def summary_line(kind: str, test_name: str | None, exc_type: str, line: int | None) -> str:
    name = f" {test_name}" if test_name else ""
    return f"{kind}{name} | {exc_type} | line={line if line is not None else '-'}"


def parse_failures(error_output: str) -> list[Failure]:
    """Relit les lignes de synthèse. Liste vide si le format est absent."""
    failures = []
    for kind, name, exc_type, line in _SUMMARY_RE.findall(error_output or ""):
        failures.append(
            Failure(kind, name or None, exc_type, None if line == "-" else int(line))
        )
    return failures
