# Journal individuel — Aguira

## Rôle et responsabilités

Équipe B — Développement du service FastAPI `/chat`, gestion des sessions SQLite et routeur SLM-first.

## Avancement

### 9 décembre 2026
- Prise en main de GitHub et Antigravity.
- Création de la branche `feat/chat-endpoint`.
- Première implémentation du service FastAPI, du stockage SQLite et du routeur.
- Validation de cinq tests avec le FakeProvider.
- Vérification manuelle des réponses HTTP et de la récupération des sessions.

### 29 décembre 2026
- Publication de la contribution et création de la PR #80.
- Analyse des nouveaux contrats et des modules disponibles dans `main`.
- Identification des incompatibilités entre le prototype initial et les contrats partagés.

### 30 décembre 2026
- Intégration des nouveaux contrats et du moteur socratique.
- Résolution des conflits de fusion.
- Adaptation de la persistance SQLite et de la logique de routage.
- Validation de 30 tests locaux en 1,12 seconde.
- Publication des corrections sur GitHub.

## Décisions techniques

- SQLite pour conserver les conversations entre plusieurs requêtes.
- Utilisation du FakeProvider pour tester sans GPU ni clé API.
- Seuil d'escalade provisoire de deux échecs consécutifs après le dernier niveau d'indice, à valider avec l'équipe C.
- Respect des contrats partagés sans modification de leurs interfaces.

## Difficultés rencontrées

- Contrats initialement indisponibles.
- Erreurs d'importation Python.
- Conflits Git liés à l'évolution de la branche principale.
- Incompatibilité entre les anciennes et nouvelles interfaces.

## Utilisation de l'intelligence artificielle

ChatGPT a été utilisé comme outil d'accompagnement pour :

1. Approfondir les concepts de Git, FastAPI et SQLite.
2. Aider à l'implémentation du code Python et à la préparation des tests.
3. Identifier les causes des erreurs et proposer des pistes de résolution des conflits Git.
4. Mieux comprendre les contrats partagés et structurer la documentation technique.

Les tests locaux et les opérations Git ont été exécutés personnellement.

## Prochaines étapes

- Intégration des providers réels et du TestReport de l'équipe A.
- Validation collective du routeur.
- Relecture et validation de la PR #80.
- Approfondissement de la compréhension du code pour la soutenance.