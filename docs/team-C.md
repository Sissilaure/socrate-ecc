# Équipe C : évaluation et qualité

## Répartition
| Membre | GitHub | Responsabilité | Module | Tâches |
|---|---|---|---|---|
| Mouad | @elhajarmouad-07 | Jeu de données, pipeline d'évaluation, juge | `data/`, `eval/dataset.py`, `eval/report.py`, `eval/thresholds.toml`, `eval/run.py`, `eval/simulate.py`, `eval/judge.py`, `eval/agreement.py` | C01-C10 |
| Nawfal | @ABNAWFAL | À compléter | À compléter | À compléter |
| À compléter | | | | |

Chaque membre complète sa ligne et choisit ses tâches dans la liste ci-dessous
(colonne « Responsable »), puis ajoute ses dossiers dans `.github/CODEOWNERS`.

## Liste des tâches
| N° | Sprint | Tâche | Responsable | Issue / PR |
|---|---|---|---|---|
| C01 | 3 | Jeu de 30 exercices annotés et vérification automatique | Mouad | #4, #5 |
| C02 | 3 | Format du rapport d'évaluation, métriques et seuils (RFC 002) | Mouad | #6, #7 |
| C03 | 3 | `python -m eval.run` et 4 profils d'étudiants simulés à règles | Mouad | #8, #9 |
| C04 | 5 | `simulate` utilise le `State` des contrats (réponse RFC 001) | Mouad | #68, #69 |
| C05 | 5 | Répartition de l'équipe C, CODEOWNERS, journal | Mouad | #70, #71 |
| C06 | 5 | `simulate(profile, engine_url)` contre le `/chat` (contrat `Evaluator`) | Mouad | #72, #73 |
| C07 | 5 | Grille d'annotation et `judge(dialogue, rubric)` avec sorties validées | Mouad | #74, #75 |
| C08 | 5 | `agreement(human, judge)` : kappa de Cohen | Mouad | #76, #77 |
| C09 | 5 | Passer de 30 à 60 exercices annotés | Mouad | #78, #79 |
| C10 | 5 | Brancher la justesse de `classify_error` dans le rapport | Mouad | |
| C11 | 5 | Calibrer le juge avec un SLM et une API (accord avec les humains) | À prendre | |
| C12 | 5 | Stabilité du juge : même dialogue noté 5 fois | À prendre | |
| C13 | 5 | Organiser l'annotation de 10 dialogues par étudiant et mesurer l'accord entre annotateurs | À prendre | |
| C14 | 5 | Étudiants simulés par un modèle (plus réalistes que les règles) | À prendre | |
| C15 | 5 | Tableau de bord des évaluations | À prendre | |
| C16 | 6 | Protocole du pilote avec de vrais étudiants | À prendre | |
| C17 | 6 | Analyse du pilote, réponse à la question 5 du README | À prendre | |
| C18 | 6 | Rapport comparatif final, réponse à la question 4 du README | À prendre | |
| C19 | hors sprint | Red teaming : banque d'attaques pour extraire la solution | À prendre | |

## Interfaces avec les autres équipes
- **Équipe A** : reçoit le jeu annoté (`data/exercises.toml`) pour mesurer
  `classify_error`, et les seuils (`eval/thresholds.toml`). Chaque PR sur
  `prompts/` ou les garde-fous joint un rapport `eval.run`.
- **Équipe B** : fournit `/chat` et les journaux d'appels (latence, coût) ;
  reçoit les rapports de comparaison qui servent à régler `k`.
- **CI** : `python -m eval.run --provider fake --check` bloque toute PR qui ne
  respecte pas les seuils.

## Règles de travail
- Une issue par tâche (étiquette `team-C`), une PR par issue, 400 lignes au maximum.
- Messages de commit au format Conventional Commits.
- Aucun merge sans CI verte et sans une relecture.
- Toute modification de `eval/thresholds.toml` est relue par les équipes A et B.

## Historique de la répartition
- 2026-12-29 : première version (Mouad).
