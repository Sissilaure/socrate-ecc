"""Crée labels, jalons et issues de l'équipe A avec GitHub CLI (gh).

Usage : python scripts/create_backlog.py            (aperçu, ne crée rien)
        python scripts/create_backlog.py --apply    (création réelle)
        ajouter --project "Nom du tableau" pour ranger les issues dans le tableau partagé
"""

import argparse
import json
import subprocess

MILESTONES = {
    "v0.1": "2026-12-14",
    "v0.2": "2026-12-21",
    "v0.3": "2026-12-28",
    "v1.0": "2027-01-08",
}

# (numéro, jalon, titre, responsable, dépend de, points)
TASKS = [
    (1, "v0.1", "Contrats, FakeProvider et CI minimale", "Hanaa", "-", 1),
    (2, "v0.1", "Lire les contrats", "Chacun", "1", 2),
    (3, "v0.1", "docs/team-A.md et CODEOWNERS", "Hanaa", "2", 2),
    (4, "v0.1", "Backlog, issues et tableau", "Hanaa", "3", 2),
    (5, "v0.1", "Journal personnel", "Chacun", "3", 1),
    (6, "v0.1", "Désigner le lead d'intégration du routeur", "Hanaa", "3", 1),
    (7, "v0.1", "RFC des types partagés", "Ilona, Hanaa", "2", 5),
    (8, "v0.1", "State et Message avec session_id unique", "Hanaa", "7", 2),
    (9, "v0.1", "Engine.respond avec réponses placeholder", "Hanaa", "8", 3),
    (10, "v0.1", "Tests de contrat de Engine", "Hanaa", "9", 3),
    (11, "v0.1", "run_tests minimal", "Ilona", "7", 3),
    (12, "v0.1", "Première PR mergée par personne", "Chacun", "3", 2),
    (13, "v0.2", "Obtenir les réponses de l'équipe B", "Hanaa", "7", 1),
    (14, "v0.2", "Obtenir jeu annoté et seuils de l'équipe C", "Hanaa", "7", 1),
    (15, "v0.2", "run_tests complet et bac à sable", "Ilona", "11", 5),
    (16, "v0.2", "classify_error", "Ilona", "15", 8),
    (17, "v0.2", "Mesurer la justesse de classify_error", "Ilona", "14, 16", 2),
    (18, "v0.2", "next_hint_level", "Hanaa", "8", 3),
    (19, "v0.2", "Premiers prompts slm et api", "Cherifa", "14", 5),
    (20, "v0.2", "render_prompt", "Cherifa", "8, 13, 19", 3),
    (21, "v0.2", "Brancher le moteur réel", "Hanaa", "13, 16, 18, 20", 8),
    (22, "v0.2", "Tester les prompts sur un vrai SLM", "Cherifa", "20", 3),
    (23, "v0.2", "Rapports d'évaluation des PR sur prompts/", "Cherifa", "14", 2),
    (24, "v0.2", "leak_score", "Gael", "14", 5),
    (25, "v0.2", "Détection d'insistance", "Gael", "8", 3),
    (26, "v0.3", "Boucle de régénération", "Gael", "24, 25", 5),
    (27, "v0.3", "Brancher les garde-fous", "Gael", "21, 26", 5),
    (28, "v0.3", "Test : la solution n'apparaît jamais", "Gael", "27", 2),
    (29, "v0.3", "Livrer TestReport au routeur", "Ilona, Hanaa", "7, 15", 5),
    (30, "v0.3", "Taux de fuite sous le seuil", "Gael, Cherifa", "27", 5),
    (31, "v0.3", "Annoter 10 dialogues", "Chacun", "14", 2),
    (33, "v1.0", "Analyser les cas d'échec", "Chacun", "30", 3),
    (34, "v1.0", "Section README du moteur et question 1", "Gael", "33", 3),
    (35, "v1.0", "Observations pour la question 3", "Cherifa", "30", 2),
    (36, "v1.0", "Tag v1.0 et docker compose up", "Hanaa", "34, 35", 3),
]


def gh(*args: str) -> str:
    result = subprocess.run(
        ["gh", *args], capture_output=True, text=True, encoding="utf-8", check=True
    )
    return result.stdout


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--project")
    args = parser.parse_args()

    if not args.apply:
        for number, milestone, title, owner, _, points in TASKS:
            print(f"[{milestone}] A{number:02d} {title} ({owner}, {points} pts)")
        print(f"\n{len(TASKS)} issues. Relancer avec --apply pour les créer.")
        return

    gh("label", "create", "team-A", "--color", "555555", "--force")
    existing = gh("api", "repos/{owner}/{repo}/milestones?state=all", "--jq", ".[].title").split()
    for name, due in MILESTONES.items():
        if name not in existing:
            gh(
                "api", "repos/{owner}/{repo}/milestones",
                "-f", f"title={name}", "-f", f"due_on={due}T23:00:00Z",
            )

    listed = gh(
        "issue", "list", "--label", "team-A", "--state", "all",
        "--limit", "200", "--json", "title",
    )
    done = {issue["title"] for issue in json.loads(listed)}
    for number, milestone, title, owner, depends, points in TASKS:
        full_title = f"A{number:02d} {title}"
        if full_title in done:
            continue
        body = f"Responsable : {owner}\nDépend de : {depends}\nEstimation : {points} points"
        command = [
            "issue", "create", "--title", full_title, "--body", body,
            "--label", "team-A", "--milestone", milestone,
        ]
        if args.project:
            command += ["--project", args.project]
        print(gh(*command).strip())


if __name__ == "__main__":
    main()
