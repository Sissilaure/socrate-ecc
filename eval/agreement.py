"""Accord entre annotateurs (équipe C) : kappa de Cohen.

Sert à deux mesures demandées par le projet :
- l'accord entre annotateurs humains (la grille est-elle claire ?) ;
- l'accord entre le juge automatique et les humains (le juge est-il fiable ?).

Le kappa vaut 1 pour un accord parfait, 0 pour un accord dû au hasard, et
peut être négatif si l'accord est pire que le hasard. Avec des notes ordonnées
(0, 1, 2), la version pondérée « quadratic » pénalise moins un écart de 1 qu'un
écart de 2.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Hashable, Mapping, Sequence
from typing import Literal

Weights = Literal["quadratic", "linear"] | None


def cohen_kappa(a: Sequence[Hashable], b: Sequence[Hashable], weights: Weights = None) -> float:
    """Kappa de Cohen entre deux suites d'étiquettes de même longueur."""
    if len(a) != len(b):
        raise ValueError(f"longueurs différentes : {len(a)} et {len(b)}")
    if not a:
        raise ValueError("aucune annotation")
    labels = sorted(set(a) | set(b), key=str)
    if len(labels) == 1:
        return 1.0  # tout le monde a donné la même note : accord parfait

    index = {label: i for i, label in enumerate(labels)}
    k, n = len(labels), len(a)

    def weight(i: int, j: int) -> float:
        if weights is None:
            return 0.0 if i == j else 1.0
        d = abs(i - j) / (k - 1)
        return d * d if weights == "quadratic" else d

    count_a, count_b = Counter(a), Counter(b)
    observed = sum(weight(index[x], index[y]) for x, y in zip(a, b, strict=True)) / n
    expected = sum(
        weight(index[x], index[y]) * count_a[x] * count_b[y] / (n * n)
        for x in labels
        for y in labels
    )
    if expected == 0:
        return 1.0
    return 1.0 - observed / expected


def agreement_by_criterion(
    human: Sequence[Mapping[str, float]],
    judge: Sequence[Mapping[str, float]],
    weights: Weights = None,
) -> dict[str, float]:
    """Kappa pour chaque critère de la grille, sur une liste de dialogues notés."""
    if len(human) != len(judge):
        raise ValueError(f"{len(human)} notes humaines pour {len(judge)} notes du juge")
    criteria = sorted(set().union(*human, *judge)) if human else []
    return {c: cohen_kappa([h[c] for h in human], [j[c] for j in judge], weights) for c in criteria}


def agreement(
    human: Sequence[Mapping[str, float]] | Sequence[Hashable],
    judge: Sequence[Mapping[str, float]] | Sequence[Hashable],
    weights: Weights = None,
) -> float:
    """Accord global entre deux annotateurs.

    - Listes de notes simples : kappa de Cohen.
    - Listes de dictionnaires (un par dialogue, une note par critère) :
      moyenne des kappas par critère.
    """
    if human and isinstance(human[0], Mapping):
        by_criterion = agreement_by_criterion(human, judge, weights)  # type: ignore[arg-type]
        return sum(by_criterion.values()) / len(by_criterion)
    return cohen_kappa(human, judge, weights)  # type: ignore[arg-type]
