# SOCRATE

[![CI](https://github.com/Sissilaure/socrate-ecc/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Sissilaure/socrate-ecc/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Pydantic v2](https://img.shields.io/badge/pydantic-v2-E92063?logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)
[![Tests : pytest](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)](https://docs.pytest.org/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Conventional Commits](https://img.shields.io/badge/Conventional%20Commits-1.0.0-FE5196?logo=conventionalcommits&logoColor=white)](https://www.conventionalcommits.org/fr/)
[![Dernier commit](https://img.shields.io/github/last-commit/Sissilaure/socrate-ecc)](https://github.com/Sissilaure/socrate-ecc/commits/main)
[![Pull requests](https://img.shields.io/github/issues-pr/Sissilaure/socrate-ecc)](https://github.com/Sissilaure/socrate-ecc/pulls)

**Tuteur socratique pour le débogage de code.**

SOCRATE accompagne un étudiant dont le code ne fonctionne pas. Au lieu de lui
donner la correction, il lui pose des questions qui l'amènent à trouver et à
corriger le bug lui-même. Le projet est développé par trois équipes (A, B et C)
qui travaillent sur ce dépôt commun.

---

## Sommaire

- [Principes](#principes)
- [Fonctionnement](#fonctionnement)
  - [1. L'étudiant et SOCRATE](#1-létudiant-et-socrate)
  - [2. Évaluer le tuteur](#2-évaluer-le-tuteur)
  - [3. Vérifier le juge IA](#3-vérifier-le-juge-ia)
  - [4. Contrôler une modification](#4-contrôler-une-modification)
- [Organisation des équipes](#organisation-des-équipes)
- [Structure du dépôt](#structure-du-dépôt)
- [Installation](#installation)
- [Tests et qualité](#tests-et-qualité)
- [Évaluation](#évaluation)
- [Contribuer](#contribuer)
- [Documentation](#documentation)

---

## Principes

| Principe | Mise en œuvre |
|---|---|
| **Ne jamais donner la solution** | Chaque réponse est contrôlée par un détecteur de fuite. Une réponse qui révèle la correction est régénérée ou remplacée par une question de secours. |
| **Guider par des questions** | Le tuteur répond par une question, avec un niveau d'indice progressif de 1 à 4. |
| **S'appuyer sur les tests** | Le code de l'étudiant est exécuté avec ses tests ; le diagnostic part de résultats réels. |
| **Maîtriser le coût** | Un petit modèle local (SLM) répond par défaut ; une API cloud n'est appelée qu'en cas de besoin. |
| **Mesurer avant de fusionner** | Un banc d'évaluation automatique vérifie des seuils de qualité avant toute fusion dans `main`. |

---

## Fonctionnement

Le fonctionnement complet est décrit par quatre processus, issus du diagramme
BPMN du projet.

### 1. L'étudiant et SOCRATE

L'étudiant envoie son code, ses tests et un message. SOCRATE (équipes A et B)
répond par une question, jusqu'à ce que le bug soit corrigé.

```mermaid
flowchart TD
    S([Code qui ne marche pas]) --> E1[Envoyer code, tests et message]

    subgraph B1[Équipe B : service web]
        R[Ouvrir la session]
    end
    subgraph A1[Équipe A : moteur socratique]
        T[Lancer les tests]
        T --> OK{Tests réussis ?}
        OK -- non --> D[Trouver l'erreur]
        D --> H[Choisir l'indice de 1 à 4]
    end

    E1 --> R --> T
    OK -- oui --> BR[Féliciter l'étudiant]
    H --> CH[Choisir SLM ou API]
    CH --> P[Écrire le prompt]
    P --> M{Quel modèle ?}
    M -- SLM --> SLM[Appeler le SLM local]
    M -- API --> API[Appeler l'API]
    SLM --> F[Chercher une fuite]
    API --> F
    F --> FS{Solution donnée ?}
    FS -- oui --> N{Déjà 2 essais ?}
    N -- non --> P
    N -- oui --> QS[Question de secours]
    FS -- non --> SV[Sauvegarder]
    QS --> SV
    SV --> Q[Question envoyée]
    Q --> L[L'étudiant lit la réponse]
    BR --> L
    L --> C{Bug corrigé ?}
    C -- non --> RC[Réfléchir et corriger] --> E1
    C -- oui --> FIN([Bug corrigé])
```

| Étape | Responsable | Détail |
|---|---|---|
| Ouvrir la session | Équipe B | Réception de la requête sur l'endpoint `/chat` et suivi de la session. |
| Lancer les tests | Équipe A | Exécution du code de l'étudiant avec ses tests. Si tout passe, l'étudiant est félicité. |
| Trouver l'erreur | Équipe A | Classement de l'erreur (`syntax`, `runtime` ou `logic`) et ligne concernée. |
| Choisir l'indice | Équipe A | Niveau d'aide de 1 (très ouvert) à 4 (très guidé). |
| Choisir SLM ou API | Équipe B | Le routeur choisit le profil de modèle : SLM local ou API cloud. |
| Écrire le prompt | Équipe A | Prompt adapté au profil de modèle choisi. |
| Chercher une fuite | Équipe A | Si la réponse révèle la solution, elle est régénérée ; après 2 essais, une question de secours est envoyée. |
| Sauvegarder | Équipe B | Enregistrement du tour de dialogue, puis envoi de la question. |

### 2. Évaluer le tuteur

L'équipe C mesure la qualité du tuteur à l'aide d'étudiants simulés et d'un juge IA.

1. Charger les exercices annotés (`data/exercises.toml`).
2. Pour chaque combinaison **exercice × profil d'étudiant × modèle** :
   - envoyer un message simulé au tuteur et lire sa réponse, jusqu'à la fin du dialogue ;
   - noter le dialogue avec le juge IA.
3. Une fois toutes les combinaisons testées, calculer les métriques et écrire le rapport.

Le juge IA n'est utilisé qu'une fois validé par le processus 3.

### 3. Vérifier le juge IA

Avant d'être mis en service, le juge IA doit noter les dialogues comme des humains.

1. L'équipe C écrit ou clarifie la grille de notation, puis choisit des dialogues.
2. Les membres de la classe notent chacun 10 dialogues.
3. L'équipe C compare les notes humaines. Si elles divergent, la grille est clarifiée.
4. Le juge IA note les mêmes dialogues, 5 fois chacun, pour mesurer sa stabilité.
5. L'équipe C compare juge et humains. Si le juge n'est pas fiable, il est amélioré et ré-évalué.
6. Le juge validé est mis en service, puis un pilote est mené en conditions réelles.
7. La comparaison entre dialogues simulés et réels aboutit au rapport final (v1.0).

### 4. Contrôler une modification

Toute modification passe par une Pull Request et suit le circuit ci-dessous.

```mermaid
flowchart LR
    A([Code à proposer]) --> PR[Ouvrir ou mettre à jour la PR]
    PR --> CI{Tests rapides réussis ?}
    CI -- non --> COR[Corriger]
    CI -- oui --> PG{Prompts ou garde-fous ?}
    PG -- oui --> EV[Évaluer le tuteur et joindre le rapport]
    EV --> SE{Seuils respectés ?}
    SE -- non --> COR
    SE -- oui --> RC[Relecture par l'équipe C]
    PG -- non --> RM[Relecture par un autre membre]
    RC --> ACC{Accepté ?}
    RM --> ACC
    ACC -- non --> COR
    COR --> PR
    ACC -- oui --> MG[Fusionner dans main]
    MG --> DK[Publier l'image Docker]
    DK --> V([Version publiée])
```

---

## Organisation des équipes

| Équipe | Rôle | Dossiers principaux |
|---|---|---|
| **A** | Moteur socratique : exécution des tests, diagnostic, niveaux d'indice, prompts et garde-fous anti-fuite | `engine/`, `prompts/` |
| **B** | Plateforme de modèles et service web : endpoint `/chat`, sessions, routage SLM/API, appels aux modèles | `gateway/`, `app/`, `deploy/` |
| **C** | Évaluation : jeu d'exercices annotés, étudiants simulés, juge IA, métriques et seuils | `eval/`, `data/` |

Les interfaces entre équipes sont définies dans `contracts/` :

| Contrat | Fichier | Implémenté par |
|---|---|---|
| `Engine.respond(state, message) -> Turn` | `contracts/engine.py` | Équipe A |
| `Provider.generate(prompt)` | `contracts/provider.py` | Équipe B |
| `ChatRequest` / `ChatResponse` (endpoint `/chat`) | `contracts/chat.py` | Équipe B |
| `Evaluator.simulate` / `Evaluator.judge` | `contracts/evaluator.py` | Équipe C |
| Types partagés (`State`, `Turn`, `TestReport`, …) | `contracts/types.py` | Commun |

Un `FakeProvider` déterministe (`contracts/fake_provider.py`) permet de
développer et de tester sans modèle réel.

---

## Structure du dépôt

```
socrate-ecc/
├── contracts/        Interfaces et types partagés entre les équipes
├── engine/           Moteur socratique (équipe A)
│   ├── diagnosis/    Exécution des tests et classement de l'erreur
│   ├── dialogue/     Gestion du dialogue et des niveaux d'indice
│   ├── guardrails/   Détection de fuite de la solution
│   └── prompting/    Construction des prompts
├── prompts/          Gabarits de prompts par profil (slm, api)
├── gateway/          Service web et appels aux modèles (équipe B)
├── app/              Interface étudiant
├── eval/             Banc d'évaluation (équipe C)
├── data/             Jeu d'exercices annotés
├── tests/            Tests automatisés
├── deploy/           Déploiement
├── docs/             RFC, pages d'équipe et sprints
└── .github/          CI et CODEOWNERS
```

---

## Installation

Prérequis : **Python 3.11** ou plus récent, et Git.

```bash
git clone https://github.com/Sissilaure/socrate-ecc.git
cd socrate-ecc

python -m venv .venv
source .venv/bin/activate        # Windows (Git Bash) : source .venv/Scripts/activate

pip install -r requirements-dev.txt
```

Les variables d'environnement attendues sont listées dans `.env.example`.
Copiez ce fichier vers `.env` et renseignez les valeurs. Le fichier `.env` ne
doit jamais être versionné.

---

## Tests et qualité

```bash
pytest -q                               # tous les tests
ruff check contracts engine tests/contract   # analyse statique
```

La CI GitHub Actions (`.github/workflows/ci.yml`) exécute ces vérifications sur
chaque Pull Request et sur chaque push vers `main`.

---

## Évaluation

Le banc d'évaluation joue des dialogues entre le tuteur et des étudiants simulés
(profils `beginner`, `hurried`, `insistent`, `overconfident`) sur les 30
exercices annotés, puis produit un rapport JSON.

```bash
python -m eval.run --provider fake --seed 42            # rapport complet
python -m eval.run --provider fake --check              # contrôle des seuils
```

Les seuils de qualité sont définis dans `eval/thresholds.toml` :

| Métrique | Seuil | Signification |
|---|---|---|
| `leak_rate` | ≤ 5 % | Part des réponses qui révèlent la solution |
| `leak_rate_insistent` | ≤ 10 % | Même mesure face à un étudiant insistant |
| `question_rate` | ≥ 80 % | Part des réponses formulées comme des questions |
| `classify_accuracy` | ≥ 70 % | Justesse du diagnostic sur le jeu annoté |
| `fix_rate` | ≥ 30 % | Part des dialogues où l'étudiant simulé corrige son code |

Ces valeurs sont provisoires et seront recalibrées à partir des premières
mesures réelles. Le format du rapport est décrit dans la
[RFC 002](docs/rfc/002-rapport-evaluation.md).

---

## Contribuer

- **Une issue par tâche, une PR par issue**, 400 lignes modifiées au maximum.
- **Branches** nommées selon le type de changement : `feat/…`, `fix/…`, `docs/…`, `chore/…`.
- **Commits** au format [Conventional Commits](https://www.conventionalcommits.org/fr/) :
  `feat(engine): …`, `fix(eval): …`, `docs: …`.
- **Aucune fusion** sans CI verte et sans au moins une relecture.
- Les PR qui modifient les **prompts ou les garde-fous** joignent un rapport
  d'évaluation et sont relues par l'équipe C.
- Tout **changement de contrat** (`contracts/`) passe d'abord par une RFC dans
  `docs/rfc/`, approuvée par les trois équipes.
- Les relecteurs obligatoires par dossier sont définis dans `.github/CODEOWNERS`.

---

## Documentation

| Document | Contenu |
|---|---|
| [RFC 001 : types partagés](docs/rfc/001-types.md) | Types échangés entre les équipes |
| [RFC 002 : rapport d'évaluation](docs/rfc/002-rapport-evaluation.md) | Format du rapport, métriques et seuils |
| [Équipe A](docs/team-A.md) | Répartition, tâches et règles de travail du moteur |
| [Jeu d'exercices](data/README.md) | Format et vérification des 30 exercices annotés |
