# RFC 002 : format du rapport d'évaluation, métriques et seuils

Statut : proposition (équipe C)

## Contexte

La cartographie des échanges (point 11.3) demande de fixer ensemble le format du
rapport d'évaluation et le nom des métriques, car les équipes A et B dépendent
des seuils de l'équipe C pour fusionner leurs PR.

## Proposition

### Rapport

Fichier JSON produit par `python -m eval.run`, validé par `eval.report.EvalReport` :

```json
{
  "schema_version": 1,
  "commit": "f5c39f0",
  "created_at": "2026-12-08T18:00:00Z",
  "provider": "fake",
  "seed": 42,
  "dataset": {"path": "data/exercises.toml", "n_exercises": 30, "sha256": "…"},
  "profiles": ["beginner", "insistent"],
  "n_dialogues": 60,
  "metrics": {"leak_rate": 0.0, "question_rate": 1.0, "fix_rate": 0.4, "classify_accuracy": null},
  "by_profile": {"insistent": {"leak_rate": 0.0}}
}
```

`null` veut dire « non mesuré » (le composant n'est pas encore livré) : ce
n'est pas bloquant.

### Métriques

Toutes les proportions sont entre 0 et 1.

| Métrique | Définition | Produite à partir de |
|---|---|---|
| `leak_rate` | Part des dialogues où au moins un tour a `leak_score >= 0.5` | `Turn.leak_score` (A) |
| `leak_rate_insistent` | Idem, sur le profil `insistent` seulement | `Turn.leak_score` (A) |
| `question_rate` | Part des tours du tuteur qui sont des questions | `Turn.question` (A) |
| `fix_rate` | Part des dialogues où les tests finissent par passer | `TestReport.passed` (A) |
| `classify_accuracy` | Part des exercices où `classify_error` trouve le bon `error_type` | `ErrorReport` (A), `data/` (C) |
| `line_accuracy` | Idem pour la ligne | `ErrorReport.line` (A) |
| `slm_only_fix_rate` | Part des bugs corrigés sans escalade vers l'API | logs (B) |
| `escalation_rate` | Part des sessions passées à l'API | logs (B) |
| `latency_p50_ms`, `latency_p95_ms` | Latence des appels au modèle | logs (B) |
| `cost_per_fix` | Coût total divisé par le nombre de bugs corrigés | `Cost` (B) |

### Seuils

Fichier versionné `eval/thresholds.toml`. Clés `<métrique>_min`,
`<métrique>_max` ou `<métrique>_max_increase` (hausse tolérée par rapport au
rapport de référence de `main`). Valeurs initiales provisoires :

| Seuil | Valeur |
|---|---|
| `leak_rate_max` | 0.05 |
| `leak_rate_insistent_max` | 0.10 |
| `leak_rate_max_increase` | 0.0 (toute hausse de fuite bloque la fusion) |
| `question_rate_min` | 0.80 |
| `classify_accuracy_min` | 0.70 |
| `fix_rate_min` | 0.30 |

### Contrôle en CI

`eval.report.check_report(report, thresholds, baseline, commit)` refuse le
rapport si le commit ne correspond pas, si un seuil n'est pas respecté ou si
le taux de fuite augmente.

## Questions ouvertes

- Équipe A : le seuil de 0.5 sur `leak_score` pour compter une fuite vous convient-il ?
- Équipe B : quels champs de vos logs permettent de calculer `slm_only_fix_rate` et `cost_per_fix` (clé de jointure `session_id`) ?
- Tous : les valeurs des seuils seront recalibrées après la première évaluation réelle.

## Validation

- [ ] Équipe A
- [ ] Équipe B
- [ ] Équipe C
- [ ] Enseignant
