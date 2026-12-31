"""Harnais exécuté DANS le sous-processus du bac à sable.

Il est copié dans le dossier temporaire par ``runner.run_tests`` puis lancé
avec ``python -I``. Il ne doit rien importer du moteur.

Entrée (dans le dossier courant) : solution.py et test_solution.py.
Sortie : result.json.

Les tests sont les fonctions ``test_*`` de premier niveau. Si le fichier de
tests n'en contient aucune, il est exécuté tel quel (suite d'``assert``).
"""

import ast
import json
import sys
import traceback
import types

STUDENT_FILE = "solution.py"
TESTS_FILE = "test_solution.py"
MAX_FRAMES = 6
MAX_LINE_CHARS = 200


def _block_network():
    """Coupe le réseau côté Python (pas une isolation complète du système)."""
    import socket

    def _blocked(*_args, **_kwargs):
        raise OSError("Accès réseau interdit dans le bac à sable")

    socket.socket = _blocked
    socket.create_connection = _blocked
    socket.getaddrinfo = _blocked


def _describe(exc):
    """Renvoie (type, ligne dans le code étudiant ou None, traceback court)."""
    frames = [
        f
        for f in traceback.extract_tb(exc.__traceback__)
        if f.filename in (STUDENT_FILE, TESTS_FILE)
    ]
    student_lines = [f.lineno for f in frames if f.filename == STUDENT_FILE]
    line = student_lines[-1] if student_lines else None
    if isinstance(exc, SyntaxError) and exc.filename == STUDENT_FILE:
        line = exc.lineno
    text = "".join(traceback.format_list(frames[-MAX_FRAMES:]))
    text += "".join(traceback.format_exception_only(type(exc), exc))
    short = "\n".join(line[:MAX_LINE_CHARS] for line in text.splitlines())
    return type(exc).__name__, line, short


def _test_names(tests_src):
    try:
        tree = ast.parse(tests_src, TESTS_FILE)
    except SyntaxError:
        return []
    return [
        n.name
        for n in tree.body
        if isinstance(n, ast.FunctionDef) and n.name.startswith("test")
    ]


def _load_error(exc):
    exc_type, line, tb = _describe(exc)
    return {"exc": exc_type, "line": line, "tb": tb}


def main():
    with open(STUDENT_FILE, encoding="utf-8") as fh:
        student_src = fh.read()
    with open(TESTS_FILE, encoding="utf-8") as fh:
        tests_src = fh.read()
    names = _test_names(tests_src)
    out = {"names": names, "load_error": None, "results": []}

    _block_network()

    module = types.ModuleType("solution")
    module.__file__ = STUDENT_FILE
    sys.modules["solution"] = module
    namespace = {"__name__": "test_solution"}

    try:
        exec(compile(student_src, STUDENT_FILE, "exec"), module.__dict__)  # noqa: S102
        namespace.update(module.__dict__)
        namespace["__name__"] = "test_solution"
        tests_code = compile(tests_src, TESTS_FILE, "exec")
        if names:
            exec(tests_code, namespace)  # noqa: S102
    except BaseException as exc:  # noqa: BLE001 : tout échec est rapporté
        out["load_error"] = _load_error(exc)
        return out

    if names:
        runners = [(name, namespace[name]) for name in names if name in namespace]
    else:
        runners = [("tests", lambda: exec(tests_code, namespace))]  # noqa: S102

    for name, fn in runners:
        try:
            fn()
            out["results"].append({"name": name, "ok": True})
        except BaseException as exc:  # noqa: BLE001
            exc_type, line, tb = _describe(exc)
            out["results"].append(
                {"name": name, "ok": False, "exc": exc_type, "line": line, "tb": tb}
            )
    return out


if __name__ == "__main__":
    result = main()
    with open("result.json", "w", encoding="utf-8") as fh:
        json.dump(result, fh)
