"""Échelle d'indices (tâche 18) : de 1 (le plus vague) à 4 (le plus précis).

Règles :
- le niveau ne baisse jamais et ne dépasse pas 4 ;
- il monte d'un cran au plus par appel ;
- il monte seulement quand les tests ont été relancés sans progrès,
  c'est-à-dire pas moins de tests en échec qu'au tour précédent ;
- l'insistance de l'étudiant ne le fait pas monter :
  insister ne donne pas droit à un meilleur indice.

Cette fonction ne modifie pas l'état : celui qui le tient (l'équipe B) enregistre
le nouveau niveau, `attempts` et `last_test_report`.
"""

from contracts.types import State, TestReport

MIN_HINT_LEVEL = 1
MAX_HINT_LEVEL = 4


def next_hint_level(state: State, report: TestReport | None = None) -> int:
    """Niveau d'indice à utiliser pour le prochain tour."""
    level = min(MAX_HINT_LEVEL, max(MIN_HINT_LEVEL, state.hint_level))

    # Premier tour, ou aucun nouveau résultat de tests : rien ne justifie de monter.
    if state.attempts == 0 or report is None:
        return level

    # L'étudiant a réussi : le niveau n'a plus d'importance.
    if report.passed:
        return level

    previous = state.last_test_report
    if previous is not None and report.n_failed < previous.n_failed:
        return level  # il progresse : on garde le même niveau

    return min(MAX_HINT_LEVEL, level + 1)
