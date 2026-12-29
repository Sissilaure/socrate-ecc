# Journal de Mouad (équipe C : jeu de données, pipeline d'évaluation, juge)

## Semaine du 7 décembre 2026

### Fait
- Environnement prêt : Git configuré, environnement Python `.venv`, accès en écriture au dépôt vérifié.
- Jeu de 30 exercices annotés (C01, PR #5) : 8 `syntax`, 10 `runtime`, 12 `logic`.
- Format du rapport, métriques et seuils (C02, PR #7, RFC 002).
- `python -m eval.run` et 4 profils d'étudiants simulés (C03, PR #9).

### Décisions
- Exercices en TOML plutôt qu'en JSON : les chaînes multilignes restent lisibles, ce qui facilite la relecture des annotations par l'équipe A.
- Chaque exercice est vérifié automatiquement : le code buggé échoue de la façon annoncée, la solution passe les tests, la ligne annotée fait partie des lignes corrigées. Les exercices sont exécutés dans un sous-processus avec limite de temps.
- Pour une erreur `runtime`, `line` est la ligne à corriger, pas forcément celle où Python lève l'exception (exemple `run_10`).
- Une métrique non mesurée (`null`) ne bloque pas la CI : elle le deviendra quand le composant qui la produit sera livré.
- L'équipe C mesure la fuite elle-même (une ligne corrigée de la solution apparaît dans la réponse), indépendamment du `leak_score` de l'équipe A.

### Impasses
- Première PR « empilée » sur une branche non fusionnée : la PR affichait les commits des deux. Résolu en attendant la fusion de la première avant d'ouvrir la suivante vers `main`.

## Semaine du 28 décembre 2026

### Fait (PR ouvertes le 29 décembre, en attente de relecture)
- C04, PR #69 : `simulate` construit et met à jour un vrai `State`, en réponse à la question de la RFC 001 ; `eval.run --provider engine` évalue le moteur de l'équipe A.
- C05, PR #71 : répartition de l'équipe C (`docs/team-C.md`), CODEOWNERS et ce journal.
- C06, PR #73 : `simulate_url(profile, engine_url)` joue les dialogues par HTTP contre `/chat` ; `eval.run --engine-url` évalue une version déployée. Essai réel contre `uvicorn gateway.main:app`.
- C07, PR #75 : grille d'annotation de 6 critères (0, 1, 2) et `judge(dialogue, rubric)` ; un juge à règles pour la CI et un juge par modèle (n'importe quel `Provider`).
- C08, PR #77 : `agreement` (kappa de Cohen simple ou pondéré, par critère).
- C09, PR #79 : 60 exercices (16 `syntax`, 20 `runtime`, 24 `logic`).

### Décisions
- `simulate_url` passe uniquement par HTTP : l'équipe C peut évaluer n'importe quelle version déployée sans importer le code des autres équipes.
- Le juge voit la solution de référence pour repérer une fuite : il n'est pas le tuteur et sa réponse n'est jamais montrée à l'étudiant.
- Le kappa est codé sans scikit-learn, pour ne pas ajouter de dépendance ; les valeurs de référence des tests sont calculées à la main.

### Impasses
- Un test du kappa pondéré attendait 0,8 ; le calcul à la main donne 0,75 : c'était le test qui était faux.
- `ruff --fix` avait aussi modifié des fichiers déjà corrigés dans une autre PR, ce qui aurait créé des conflits : modifications annulées, chaque PR ne touche que ses fichiers.

### Prochaines étapes
- Faire relire et fusionner les PR #69 à #79.
- C10 : brancher la justesse de `classify_error` dans le rapport quand l'équipe A l'aura livré.
- Faire au moins 6 relectures argumentées (PR #2 et #3 en attente).

### Reviews de PR faites
- (compteur : 0 sur 6 minimum)

## Usage de l'IA
J'utilise un assistant de code (Claude Code) dans VS Code.

| Tâche | Ce que l'IA a fait | Ce que j'ai fait |
|---|---|---|
| C01 jeu de 30 exercices | Proposition des exercices et du script de vérification | Choix de la répartition par type, relecture des exercices |
| C02 rapport et seuils | Premier jet du schéma et de la RFC 002 | Choix des métriques et des seuils provisoires |
| C03 `eval.run` | Écriture de la commande et des tests | Vérification des résultats, ouverture des PR |
| C04 `State` | Adaptation de `simulate` au contrat | Lecture de la RFC 001, choix des relecteurs |
| C06-C09 juge, kappa, HTTP, 60 cas | Écriture du code, des tests et des exercices, création des issues et PR | Choix des tâches et du périmètre, relecture |
| Git et GitHub | Explication des branches, commits, push et PR | Création des issues et PR, fusion de la PR #7 |

Limites constatées : tout ce qui est produit est vérifié par des tests automatiques ; les valeurs des seuils restent un choix humain, à recalibrer avec les premières mesures réelles.
