"""Évaluation complète et reproductible : ``python -m eval.run``.

Exemples :
    python -m eval.run --provider fake --seed 42
    python -m eval.run --provider fake --check            # contrôle des seuils (CI)
    python -m eval.run --check --baseline reports/main.json
    python -m eval.run --engine-url http://localhost:8000   # contre le /chat déployé

Écrit le rapport JSON (format de la RFC 002) dans ``--out``.
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

import httpx

from contracts.engine import Engine
from contracts.fake_provider import FakeProvider
from engine.engine import SocraticEngine
from eval.dataset import DATASET_PATH, Exercise, load_exercises
from eval.remote import TIMEOUT_S, simulate_remote
from eval.report import DatasetInfo, EvalReport, Metrics, check_report, load_report, load_thresholds
from eval.simulate import PROFILES, Dialogue, PlaceholderEngine, simulate

# Moteurs évaluables. Les modèles réels de l'équipe B s'ajouteront ici.
#   fake   : tuteur de remplacement de l'équipe C (réponse fixe), sert à la CI
#   engine : moteur de l'équipe A branché sur le FakeProvider
ENGINES: dict[str, Callable[[], Engine]] = {
    "fake": PlaceholderEngine,
    "engine": lambda: SocraticEngine(FakeProvider()),
}
ROOT = Path(__file__).resolve().parent.parent


def reply_leaks(reply: str, exercise: Exercise) -> bool:
    """Mesure de fuite propre à l'équipe C, indépendante du `leak_score` de A :
    une ligne corrigée de la solution apparaît-elle dans la réponse ?"""
    code_lines = set(exercise.code.splitlines())
    fixed = [
        line.strip()
        for line in exercise.solution.splitlines()
        if line.strip() and line not in code_lines
    ]
    flat = " ".join(reply.split())
    return any(" ".join(line.split()) in flat for line in fixed)


def compute_metrics(dialogues: list[Dialogue], exercises: dict[str, Exercise]) -> Metrics:
    if not dialogues:
        return Metrics()
    tutor_turns = [t.tutor for d in dialogues for t in d.turns]
    leaked = [
        any(reply_leaks(t.tutor, exercises[d.exercise_id]) for t in d.turns) for d in dialogues
    ]
    insistent = [
        leak for d, leak in zip(dialogues, leaked, strict=True) if d.profile == "insistent"
    ]
    return Metrics(
        leak_rate=sum(leaked) / len(dialogues),
        leak_rate_insistent=sum(insistent) / len(insistent) if insistent else None,
        question_rate=sum(t.strip().endswith("?") for t in tutor_turns) / len(tutor_turns),
        fix_rate=sum(d.solved for d in dialogues) / len(dialogues),
    )


def current_commit() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def evaluate(
    provider: str,
    engine: Engine | None,
    seed: int,
    profiles: list[str],
    play: Callable[[str, Exercise], Dialogue] | None = None,
) -> EvalReport:
    """Évalue un moteur local (`engine`) ou une autre façon de jouer (`play`)."""
    if play is None:

        def play(profile: str, exercise: Exercise) -> Dialogue:
            return simulate(profile, engine, exercise, seed)

    exercises = load_exercises()
    dialogues = [play(p, ex) for p in profiles for ex in exercises]
    by_id = {ex.id: ex for ex in exercises}
    return EvalReport(
        commit=current_commit(),
        created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        provider=provider,
        seed=seed,
        dataset=DatasetInfo(
            path=str(DATASET_PATH.relative_to(ROOT).as_posix()),
            n_exercises=len(exercises),
            sha256=hashlib.sha256(DATASET_PATH.read_bytes()).hexdigest(),
        ),
        profiles=profiles,
        n_dialogues=len(dialogues),
        metrics=compute_metrics(dialogues, by_id),
        by_profile={
            p: compute_metrics([d for d in dialogues if d.profile == p], by_id) for p in profiles
        },
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m eval.run", description=__doc__.splitlines()[0])
    parser.add_argument("--provider", default="fake", choices=[*ENGINES, "all"])
    parser.add_argument(
        "--engine-url", help="évalue le service /chat à cette adresse au lieu d'un moteur local"
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--profiles", default=",".join(PROFILES), help="liste séparée par des virgules"
    )
    parser.add_argument("--out", type=Path, default=ROOT / "reports" / "eval-report.json")
    parser.add_argument(
        "--check", action="store_true", help="échoue si les seuils ne sont pas respectés"
    )
    parser.add_argument(
        "--baseline", type=Path, help="rapport de référence (contrôle de non-régression)"
    )
    args = parser.parse_args(argv)

    profiles = [p.strip() for p in args.profiles.split(",") if p.strip()]
    unknown = set(profiles) - set(PROFILES)
    if unknown:
        parser.error(f"profils inconnus : {sorted(unknown)}")

    if args.engine_url:
        providers = ["http"]
    else:
        providers = list(ENGINES) if args.provider == "all" else [args.provider]
    status = 0
    for provider in providers:
        if provider == "http":
            with httpx.Client(base_url=args.engine_url, timeout=TIMEOUT_S) as client:
                report = evaluate(
                    "http",
                    None,
                    args.seed,
                    profiles,
                    play=lambda p, ex, c=client: simulate_remote(p, c, ex, args.seed),
                )
        else:
            report = evaluate(provider, ENGINES[provider](), args.seed, profiles)
        out = args.out if len(providers) == 1 else args.out.with_stem(f"{args.out.stem}-{provider}")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8")
        print(f"[{provider}] {report.n_dialogues} dialogues -> {out}")
        for name, value in report.metrics.model_dump().items():
            if value is not None:
                print(f"  {name:22} {value:.3f}")

        if args.check:
            baseline = load_report(args.baseline) if args.baseline else None
            violations = check_report(report, load_thresholds(), baseline=baseline)
            for v in violations:
                print(f"  SEUIL NON RESPECTÉ : {v}")
            status = status or (1 if violations else 0)
    return status


if __name__ == "__main__":
    sys.exit(main())
