# Équipe B : plateforme, modèles et livraison

## Répartition
| Membre | GitHub | Module | Dossiers |
|---|---|---|---|
| Sylviane | @Sissilaure | Modèles locaux (Ollama), benchmark, product owner, lead d'intégration | gateway/slm/, gateway/bench/, docs/benchmark.md, docs/rfc/, docs/sprints/ |
| Alfred | @mysteriodataweb | API, journal des appels, coûts | gateway/api/, gateway/costs.py, .env.example |
| Aguira | @aguiranitiema-lab | Service /chat, sessions SQLite, routeur | gateway/main.py, gateway/router/ |
| Boubacar | @boubacarsidicoulibaly2005-crypto | Interface, Docker, livraison continue | app/, deploy/, Dockerfile, docker-compose.yml, .github/workflows/cd.yml |

Chacun écrit les tests de contrat de son module dans tests/contract/
et sait expliquer les quatre modules à la soutenance.

## Fonctions livrées
OllamaProvider (Sylviane), ApiProvider et session_cost (Alfred),
should_escalate et /chat (Aguira), interface et image publiée (Boubacar).

## Questions du README
Q1 Sylviane et Alfred. Q2 Aguira et Alfred. Q3 Sylviane.
Q5 tous, Sylviane coordonne. Q6 Sylviane. Q4 : équipe C.

## Relectures
Sylviane relit Alfred, Alfred relit Aguira, Aguira relit Boubacar, Boubacar relit Sylviane.
Une PR qui touche une frontière avec A ou C est aussi relue par cette équipe.

## Reste à faire avant le gel du code (jeudi 7 janvier)
| Tâche | Responsable | Cible |
|---|---|---|
| OllamaProvider avec tests | Sylviane | 30 déc. |
| ApiProvider, erreurs et quotas | Alfred | 30 déc. |
| /chat branché sur le moteur de A, sessions SQLite | Aguira | 2 janv. |
| Journal des appels et session_cost | Alfred | 2 janv. |
| should_escalate, k versionné | Aguira | 4 janv. |
| Interface prête pour le pilote | Boubacar | 4 janv. |
| Benchmark Q4 et Q8, docs/benchmark.md | Sylviane | 5 janv. |
| docker compose avec Ollama, livraison continue stable | Boubacar | 5 janv. |
| README final et tag v1.0 | Tous | 8 janv. |

## Historique des changements
- 2026-12-28 : première version de la répartition.
- 2026-12-28 : correction, l'ApiProvider et les coûts sont à Alfred, /chat et le routeur à Aguira.
