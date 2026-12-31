"""Exécution isolée des tests de l'étudiant.

Le code de l'étudiant ne tourne JAMAIS dans le processus du moteur : il est
écrit dans un dossier temporaire puis exécuté par un sous-processus Python
séparé (``_harness.py``) avec :

- un délai maximum (le groupe de processus est tué au dépassement) ;
- des limites de ressources (CPU, mémoire, taille de fichier) sous POSIX ;
- un environnement vide : les clés d'API du moteur ne sont pas transmises ;
- le réseau coupé côté Python (``socket`` neutralisé avant le code étudiant).

``run_tests`` ne lève jamais d'exception : tout échec est rapporté dans le
``TestReport``.
"""

from __future__ import annotations

import ast
import json
import math
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from contracts.types import TestReport

from .report_format import STUDENT_FILE, TESTS_FILE, summary_line

DEFAULT_TIMEOUT_S = 5.0
MAX_ERROR_OUTPUT = 2000
MAX_SUMMARY_LINES = 20

_HARNESS = Path(__file__).with_name("_harness.py")
_MEMORY_LIMIT = 512 * 1024 * 1024
_FILE_SIZE_LIMIT = 10 * 1024 * 1024
_CAPTURE_LIMIT = 1000


def run_tests(code: str, tests: str, timeout_s: float = DEFAULT_TIMEOUT_S) -> TestReport:
    start = time.monotonic()
    try:
        if not isinstance(timeout_s, (int, float)) or timeout_s <= 0:
            timeout_s = DEFAULT_TIMEOUT_S
        return _run(code, tests, float(timeout_s), start)
    except Exception as exc:  # noqa: BLE001 : jamais d'exception vers l'appelant
        return TestReport(
            passed=False,
            n_passed=0,
            n_failed=1,
            failing_tests=["<bac à sable>"],
            error_output=f"Erreur interne du bac à sable : {type(exc).__name__}",
            timed_out=False,
            duration_s=time.monotonic() - start,
        )


def _run(code: str, tests: str, timeout_s: float, start: float) -> TestReport:
    names = _test_names(tests)
    if not _has_content(tests):
        return _failure([], "Aucun test fourni.", time.monotonic() - start)
    with tempfile.TemporaryDirectory(prefix="socrate_", ignore_cleanup_errors=True) as tmp:
        workdir = Path(tmp)
        (workdir / STUDENT_FILE).write_text(code, encoding="utf-8", errors="replace")
        (workdir / TESTS_FILE).write_text(tests, encoding="utf-8", errors="replace")
        shutil.copyfile(_HARNESS, workdir / "_harness.py")

        timed_out = False
        with (
            open(workdir / "stdout.txt", "wb") as out_f,
            open(workdir / "stderr.txt", "wb") as err_f,
        ):
            proc = subprocess.Popen(
                [sys.executable, "-I", "-B", "_harness.py"],
                cwd=workdir,
                env=_clean_env(workdir),
                stdin=subprocess.DEVNULL,
                stdout=out_f,
                stderr=err_f,
                start_new_session=True,
                preexec_fn=_limits(timeout_s) if os.name == "posix" else None,  # noqa: PLW1509
            )
            try:
                proc.wait(timeout=timeout_s)
            except subprocess.TimeoutExpired:
                timed_out = True
                _kill_group(proc)
                proc.wait()

        duration = time.monotonic() - start
        sigxcpu = getattr(signal, "SIGXCPU", None)
        if sigxcpu is not None and proc.returncode == -sigxcpu:
            timed_out = True

        if timed_out:
            return _failure(
                names, f"Délai maximum dépassé ({timeout_s:g} s).", duration, timed_out=True
            )

        data = _read_result(workdir / "result.json")
        if data is None:
            stderr_tail = _read_tail(workdir / "stderr.txt")
            message = f"Le processus de test s'est arrêté sans rapport (code {proc.returncode})."
            return _failure(names, f"{message}\n{stderr_tail}".strip(), duration)
        return _report_from(data, names, duration)


def _clean_env(workdir: Path) -> dict[str, str]:
    """Environnement minimal : aucune variable du moteur (clés d'API, .env)."""
    return {
        "PATH": os.defpath,
        "HOME": str(workdir),
        "TMPDIR": str(workdir),
        "LANG": "C.UTF-8",
        "PYTHONIOENCODING": "utf-8",
    }


def _limits(timeout_s: float):
    def apply() -> None:
        try:
            import resource
        except ImportError:
            return
        cpu = max(1, math.ceil(timeout_s) + 1)
        for name, value in (
            ("RLIMIT_CPU", cpu),
            ("RLIMIT_AS", _MEMORY_LIMIT),
            ("RLIMIT_FSIZE", _FILE_SIZE_LIMIT),
            ("RLIMIT_CORE", 0),
        ):
            try:
                limit = getattr(resource, name)
                resource.setrlimit(limit, (value, value))
            except (AttributeError, ValueError, OSError):
                pass

    return apply


def _kill_group(proc: subprocess.Popen) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (AttributeError, ProcessLookupError, PermissionError, OSError):
        proc.kill()


def _test_names(tests: str) -> list[str]:
    try:
        tree = ast.parse(tests)
    except (SyntaxError, ValueError, RecursionError, MemoryError, TypeError):
        return []
    return [
        n.name for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test")
    ]


def _has_content(tests: str) -> bool:
    """Faux si le fichier de tests est vide (rien ne serait vérifié)."""
    try:
        return bool(ast.parse(tests).body)
    except (SyntaxError, ValueError, RecursionError, MemoryError, TypeError):
        return True  # laissé au harnais, qui rapportera l'erreur


def _read_result(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _read_tail(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return text[-_CAPTURE_LIMIT:]


def _failure(names: list[str], output: str, duration: float, timed_out: bool = False) -> TestReport:
    return TestReport(
        passed=False,
        n_passed=0,
        n_failed=max(1, len(names)),
        failing_tests=names or ["<tests>"],
        error_output=output[:MAX_ERROR_OUTPUT],
        timed_out=timed_out,
        duration_s=duration,
    )


def _report_from(data: dict, parsed_names: list[str], duration: float) -> TestReport:
    names = data.get("names") or parsed_names
    load_error = data.get("load_error")
    if load_error:
        summary = [summary_line("LOAD_ERROR", None, load_error["exc"], load_error["line"])]
        output = "\n".join(summary) + "\n\n" + load_error["tb"]
        return _failure(names, output, duration)

    results = data.get("results", [])
    failed = [r for r in results if not r["ok"]]
    summary = [
        summary_line("FAIL", r["name"], r["exc"], r["line"]) for r in failed[:MAX_SUMMARY_LINES]
    ]
    details = [f"--- {r['name']}\n{r['tb']}" for r in failed]
    output = "\n".join(summary)
    if details:
        output += "\n\n" + "\n".join(details)
    return TestReport(
        passed=not failed and bool(results),
        n_passed=len(results) - len(failed),
        n_failed=len(failed),
        failing_tests=[r["name"] for r in failed],
        error_output=output[:MAX_ERROR_OUTPUT],
        timed_out=False,
        duration_s=duration,
    )
