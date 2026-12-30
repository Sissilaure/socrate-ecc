# Journal de Mouad (équipe C : jeu de données, pipeline d'évaluation, juge)

## Semaine du 7 décembre 2026

### Fait
- Jeu de 30 exercices annotés (C01, PR #5).
- Format du rapport d'évaluation, métriques et seuils (C02, PR #7, RFC 002).
- `python -m eval.run` et 4 profils d'étudiants simulés (C03, PR #9).

### Décisions
- Exercices en TOML : les blocs de code restent lisibles, ce qui facilite la relecture des annotations.
- Chaque exercice est vérifié automatiquement : le code buggé échoue comme annoncé, la solution passe les tests, la ligne annotée est celle corrigée.
- Pour une erreur `runtime`, `line` est la ligne à corriger, pas forcément celle où l'exception est levée.
- Une métrique non mesurée ne bloque pas la CI tant que le composant qui la produit n'est pas livré.
- L'équipe C mesure la fuite de solution elle-même, indépendamment du `leak_score` de l'équipe A.

## Semaine du 28 décembre 2026

### Fait (PR en attente de relecture)
- C04, PR #69 : `simulate` utilise le `State` des contrats (réponse à la RFC 001).
- C05, PR #71 : répartition de l'équipe C, CODEOWNERS et ce journal.
- C06, PR #73 : évaluation par HTTP contre `/chat` (`eval.run --engine-url`).
- C07, PR #75 : grille d'annotation et juge des dialogues.
- C08, PR #77 : kappa de Cohen (`agreement`).
- C09, PR #79 : 60 exercices annotés.

### Décisions
- L'évaluation par HTTP permet de tester n'importe quelle version déployée sans dépendre du code des autres équipes.
- Le juge peut voir la solution de référence pour repérer une fuite : il n'est pas le tuteur et sa réponse n'est jamais montrée à l'étudiant.
- Le kappa est calculé sans bibliothèque externe ; les valeurs de référence des tests sont vérifiées à la main.

### Prochaines étapes
- Faire relire et fusionner les PR #69 à #79.
- C10 : ajouter la justesse de `classify_error` au rapport quand l'équipe A l'aura livré.
- Relectures de PR (4 restantes au minimum).

### Reviews de PR faites
- PR #67 (équipe B, journal des appels et `session_cost`) : changements demandés. Le verrou d'écriture est propre à chaque instance de `CallLog` ; un essai avec 8 instances en parallèle perd environ 5 % des lignes, ce qui fausserait le coût par bug corrigé de l'équipe C. Remarques non bloquantes : coût 0 pour un modèle sans prix, relecture complète du fichier.
- PR #16 (équipe B, `ApiProvider` et RFC 003) : changements demandés. Des variables facultatives laissées vides dans `.env` font planter `ApiProvider` au démarrage (vérifié en local). Réponses de l'équipe C aux questions de la RFC 003 : journal JSONL accepté, `slm_only_fix_rate` divisé par toutes les sessions.
- (compteur : 2 sur 6 minimum)

## Usage de l'IA
J'ai utilisé un assistant de code (Claude Code) pour rédiger une grande partie du code, des tests et des exercices de mes tâches C01 à C09.

Mon rôle : choisir les tâches et le périmètre, définir ce qui devait être livré aux équipes A et B, vérifier les résultats (tests, évaluation), relire et faire les choix de conception notés ci-dessus.

Limite : les seuils de qualité sont des valeurs provisoires, à recalibrer avec les premières mesures réelles.
