# Équipe A : moteur socratique

## Répartition
| Membre | GitHub | Responsabilité | Module | Tâches |
|---|---|---|---|---|
| Hanaa | @Hanaa-28 | Dialogue, moteur, coordination | `engine/engine.py`, `engine/dialogue/` | 1, 3, 4, 6-10, 13, 14, 18, 21, 29, 36 |
| Ilona | @ilonatemgoua | Diagnostic | `engine/diagnosis/` | 7, 11, 15-17, 29 |
| Gael | @Gael-Nikiema | Garde-fous | `engine/guardrails/` | 24-28, 30, 34 |
| Cherifa | @cherifatoukondo-collab | Prompts et évaluation | `engine/prompting/`, `prompts/` | 19, 20, 22, 23, 30, 32, 35 |

Tâches communes : 2, 5, 12, 31, 33.

## Liste des tâches
| N° | Sprint | Tâche | Responsable |
|---|---|---|---|
| 1 | 1 | Créer les contrats, le FakeProvider et la CI minimale | Hanaa |
| 2 | 1 | Lire les contrats | Chacun |
| 3 | 1 | Écrire `docs/team-A.md` et `CODEOWNERS` | Hanaa |
| 4 | 1 | Créer le backlog, les issues et le tableau du projet | Hanaa |
| 5 | 1 | Tenir son journal personnel dans `docs/members/` | Chacun |
| 6 | 1 | Désigner le lead d'intégration du routeur(point de contact des équipes B et C pour le routeur) | Hanaa |
| 7 | 1 | RFC des types partagés (`Turn`, `State`) | Ilona, Hanaa |
| 8 | 1 | Coder `State` et `Message` | Hanaa |
| 9 | 1 | `Engine.respond` avec des réponses placeholder | Hanaa |
| 10 | 1 | Tests de contrat de `Engine` | Hanaa |
| 11 | 1 | `run_tests` minimal | Ilona |
| 12 | 1 | Une première PR mergée par personne | Chacun |
| 13 | 2 | Obtenir les réponses de l'équipe B (Provider, `model_profile`, `TestReport`) | Hanaa |
| 14 | 2 | Obtenir de l'équipe C le jeu annoté, les seuils et `eval.run` | Hanaa |
| 15 | 2 | `run_tests` complet avec bac à sable | Ilona |
| 16 | 2 | `classify_error` : type d'erreur et ligne | Ilona |
| 17 | 2 | Mesurer la justesse de `classify_error` | Ilona |
| 18 | 2 | `next_hint_level` : échelle d'indices de 1 à 4 | Hanaa |
| 19 | 2 | Premiers prompts pour les profils `slm` et `api` | Cherifa |
| 20 | 2 | `render_prompt` | Cherifa |
| 21 | 2 | Brancher le moteur réel dans `Engine.respond` | Hanaa |
| 22 | 2 | Tester les prompts sur un vrai petit modèle | Cherifa |
| 23 | 2 | Joindre un rapport d'évaluation aux PR sur `prompts/` | Cherifa |
| 24 | 2 | `leak_score` : mesurer si la réponse révèle la solution | Gael |
| 25 | 2 | Détecter l'insistance de l'étudiant | Gael |
| 26 | 3 | Boucle de régénération quand une réponse fuit | Gael |
| 27 | 3 | Brancher les garde-fous dans le moteur | Gael |
| 28 | 3 | Test : la solution n'apparaît jamais | Gael |
| 29 | 3 | Livrer le `TestReport` au routeur, avec B et C | Ilona, Hanaa |
| 30 | 3 | Ramener le taux de fuite sous le seuil de l'équipe C | Gael, Cherifa |
| 31 | 3 | Annoter 10 dialogues | Chacun |
| 32 | hors sprint | Mode novice, si tout le reste est livré | Cherifa |
| 33 | 4 | Analyser les cas d'échec | Chacun |
| 34 | 4 | Section README du moteur et réponse à la question 1 | Gael |
| 35 | 4 | Observations pour la question 3 | Cherifa |
| 36 | 4 | Tag v1.0 et `docker compose up` sur machine propre | Hanaa |

## Lead d'intégration du routeur
À désigner avec les équipes B et C (tâche 6).

## Règles de travail
- Une issue par tâche, une PR par issue, 400 lignes au maximum.
- Messages de commit au format Conventional Commits.
- Aucun merge sans CI verte et sans une relecture.
- Un changement de contrat passe par une RFC dans `docs/rfc/`.

## Validation et changements
| Date | Changement | Validé par le superviseur |
|---|---|---|
| 2026-12-09 | Répartition initiale | En attente |
