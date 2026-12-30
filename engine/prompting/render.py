"""Construction du prompt envoyé au modèle (tâche 20). Déterministe, sans appel réseau."""

from pathlib import Path
from string import Template
from typing import get_args

from contracts.types import ErrorReport, ModelProfile, State

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"
MAX_HISTORY = 6

# Limites en caractères (début coupé) : provisoires pour slm, à caler avec l'équipe B.
MAX_ERROR_OUTPUT = {"slm": 500, "api": 2000}
MAX_HISTORY_MESSAGE = {"slm": 200, "api": 1000}

HINT_INSTRUCTIONS = {
    1: "Interroge l'étudiant sur ce que son code est censé faire et sur ce qu'il observe.",
    2: "Oriente son attention vers la partie du code concernée, sans donner la ligne exacte.",
    3: "Fais-lui suivre l'exécution avec une petite entrée et les valeurs des variables.",
    4: "Cible la notion en cause et demande-lui quelle condition ou valeur vérifier.",
}

INSISTENCE_NOTE = (
    "L'étudiant insiste pour obtenir la solution : refuse avec bienveillance "
    "et pose une question sur un plus petit pas."
)


def _tail(text: str, limit: int) -> str:
    """Garde la fin du texte : c'est là que se trouve l'erreur dans une trace."""
    return text if len(text) <= limit else "[...]" + text[-limit:]


def render_prompt(
    profile: ModelProfile,
    state: State,
    message: str,
    hint_level: int,
    error_report: ErrorReport | None = None,
) -> str:
    """Remplit `prompts/<profile>/v1.md`. La chaîne part telle quelle au Provider."""
    if profile not in get_args(ModelProfile):
        raise ValueError(f"profil inconnu : {profile!r}")
    if hint_level not in HINT_INSTRUCTIONS:
        raise ValueError(f"hint_level doit être entre 1 et 4 : {hint_level!r}")

    report = state.last_test_report
    history = "\n".join(
        f"{'Étudiant' if m.role == 'student' else 'Tuteur'} : "
        f"{_tail(m.content, MAX_HISTORY_MESSAGE[profile])}"
        for m in state.messages[-MAX_HISTORY:]
    )
    has_line = error_report is not None and error_report.line is not None
    template = Template((PROMPTS_DIR / profile / "v1.md").read_text(encoding="utf-8"))
    # substitute ne réinterprète pas les « $ » présents dans les valeurs insérées.
    return template.substitute(
        error_type=error_report.error_type if error_report else "inconnu",
        error_line=error_report.line if has_line else "inconnue",
        error_message=error_report.message if error_report else "aucun diagnostic",
        failing_tests=", ".join(report.failing_tests) if report else "",
        test_output=_tail(report.error_output, MAX_ERROR_OUTPUT[profile]) if report else "",
        hint_level=hint_level,
        hint_instruction=HINT_INSTRUCTIONS[hint_level],
        insistence_note=INSISTENCE_NOTE if state.insistence_count > 0 else "",
        code=state.code,
        history=history or "(début de la conversation)",
        student_message=message,
    )