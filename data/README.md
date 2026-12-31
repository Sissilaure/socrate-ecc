# Jeu d'exercices annotés (équipe C)

Fichier : `data/exercises.toml`, 60 cas (16 `syntax`, 20 `runtime`, 24 `logic`).

## Champs d'un exercice

| Champ | Type | Sens |
|---|---|---|
| `id` | `str` | Identifiant unique, préfixe `syn_`, `run_` ou `log_` |
| `error_type` | `"syntax"` \| `"runtime"` \| `"logic"` | Mêmes valeurs que `ErrorReport.error_type` (équipe A) |
| `line` | `int` | Ligne du bug dans `code`, à partir de 1 |
| `concept` | `str` | Notion travaillée *(proposé, facultatif)* |
| `code` | `str` | Code buggé soumis par l'étudiant |
| `tests` | `str` | Fonctions `test_*` avec des `assert`, exécutées après `code` dans le même espace de noms |
| `solution` | `str` | Solution de référence. **Ne jamais l'envoyer au modèle** : elle sert seulement à mesurer la fuite |

Remarque sur `line` : pour une erreur `runtime`, c'est la ligne à corriger, qui
peut différer de la ligne où Python lève l'exception (par exemple `run_10`,
`range` trop long en ligne 3, `IndexError` en ligne 4).

## Utilisation

```python
from eval.dataset import load_exercises

for ex in load_exercises():
    print(ex.id, ex.error_type, ex.line)
```

## Vérification automatique

`pytest tests/eval/test_dataset.py` contrôle chaque cas :

- le code buggé échoue de la façon annoncée (erreur de syntaxe, exception ou `assert` faux) ;
- pour `syntax`, Python signale bien la ligne annotée ;
- la solution passe tous les tests ;
- la ligne annotée fait partie des lignes modifiées par la solution.
