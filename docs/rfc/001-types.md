# RFC 001 : types partagés

Statut : proposée. Date : 2026-12-08. Auteurs : Hanaa, Ilona (équipe A).

## Proposition
Les champs de `Message`, `State`, `Turn`, `TestReport` et `ErrorReport`
sont ceux de `contracts/types.py`.

`Provider.generate(prompt: str) -> str` est la méthode d'appel d'un modèle.

## Choix à confirmer
1. `Engine.respond(state: State, message: str) -> Turn`, comme dans `eval/simulate.py`.
   Le code et les tests de l'étudiant sont dans `State`.
2. Le `TestReport` voyage dans le `Turn` ; B le recopie dans `State.last_test_report`.

## Questions ouvertes
- Équipe C : `simulate` passe un `dict` sans `hint_level` ni `attempts`. Pouvez-vous
  construire un `State` et le mettre à jour après chaque tour ?
- `leak_score(reply, solution)` : d'où vient la solution pendant une vraie session ?
  Elle ne doit apparaître ni dans un `Turn` ni dans un prompt.
- Champs de `Cost` (équipe B).

## Approbations
- [ ] Équipe A :
- [ ] Équipe B :
- [ ] Équipe C :
- [ ] Enseignant :
