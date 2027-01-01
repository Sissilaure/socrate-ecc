# RFC 003 : appel d'un modèle, coût et journal des appels

Statut : proposée. Date : 2026-12-12. Auteur : Alfred (équipe B).

## Contexte

- `Provider.generate(prompt: str) -> str` (RFC 001) ne renvoie que le texte. Les
  tokens consommés et la latence sont perdus : impossible de calculer un coût.
- La RFC 001 laisse ouverte la question des champs de `Cost` (équipe B).
- La RFC 002 demande à l'équipe B quels champs de ses logs permettent de
  calculer `slm_only_fix_rate`, `escalation_rate`, `latency_p50_ms`,
  `latency_p95_ms` et `cost_per_fix`.

Seul le provider voit le nombre de tokens que renvoie le modèle. Il doit donc le
transmettre ; une enveloppe autour de `generate -> str` ne peut pas le deviner.

## Proposition

### 1. `generate` renvoie une `Generation`

```python
class Generation(BaseModel):
    text: str
    model: str                       # ex. "qwen3:1.7b-q4_K_M", "fake"
    tokens_in: int = Field(ge=0)
    tokens_out: int = Field(ge=0)
    latency_ms: float = Field(ge=0)


class Provider(Protocol):
    def generate(self, prompt: str) -> Generation: ...
```

Le provider reste sans état : il ne connaît ni la session ni l'étudiant.
Le `FakeProvider` renvoie `model="fake"`, `latency_ms=0` et compte les tokens
en mots, pour rester déterministe.

Une panne définitive (après les reprises sur 429 et délai dépassé) lève
`ProviderError`. Elle ne doit jamais faire tomber `/chat`.

### 2. `Cost`

```python
class Cost(BaseModel):
    tokens_in: int = Field(default=0, ge=0)
    tokens_out: int = Field(default=0, ge=0)
    amount: float = Field(default=0.0, ge=0)   # en USD, devise de facturation des API
```

Le prix vient d'un fichier versionné `gateway/pricing.toml` : prix par million
de tokens en entrée et en sortie, par modèle. Un SLM local coûte 0.

### 3. Journal des appels

C'est `/chat` (équipe B) qui écrit le journal, car lui seul connaît la session.
Une ligne JSON par appel au modèle, dans `logs/calls.jsonl` (chemin réglable par
la variable `SOCRATE_CALLS_LOG`) :

| Champ | Type | Sens |
|---|---|---|
| `ts` | `str` | Date ISO 8601, UTC |
| `session_id` | `str` | Clé de jointure avec les sessions et les dialogues de C |
| `turn_index` | `int` | Numéro du tour dans la session, à partir de 0 |
| `purpose` | `"tutor"` \| `"judge"` | Le juge de C consomme aussi : on ne le compte pas dans le coût d'une session |
| `profile` | `"slm"` \| `"api"` | Le `ModelProfile` choisi par le routeur |
| `model` | `str` | Repris de `Generation.model` |
| `escalated` | `bool` | La session est passée à l'API à ce tour ou avant |
| `regenerated` | `bool` | Appel refait après une fuite détectée par A |
| `latency_ms` | `float` | Repris de `Generation.latency_ms` |
| `tokens_in`, `tokens_out` | `int` | Repris de `Generation` |
| `cost` | `float` | Montant de l'appel, calculé avec `pricing.toml` |
| `error` | `str \| null` | Type d'erreur si l'appel a échoué, sinon `null` |

### 4. `session_cost(session_id) -> Cost`

Somme des appels `purpose = "tutor"` de la session, régénérations comprises.

### 5. Calcul des métriques de la RFC 002

Sur les sessions du passage d'évaluation, jointes par `session_id` :

| Métrique | Calcul |
|---|---|
| `escalation_rate` | sessions avec au moins un appel `escalated` / sessions |
| `slm_only_fix_rate` | sessions résolues sans appel `escalated` / sessions |
| `latency_p50_ms`, `latency_p95_ms` | percentiles de `latency_ms` des appels `tutor` sans `error` |
| `cost_per_fix` | somme des `cost` des appels `tutor` / sessions résolues |

## Impact

| Fichier | Changement | Équipe |
|---|---|---|
| `contracts/types.py` | Ajout de `Generation` et `Cost` | A (propriétaire), B |
| `contracts/provider.py` | `generate` renvoie `Generation`, ajout de `ProviderError` | A, B |
| `contracts/fake_provider.py`, `tests/contract/` | Adaptation | A, B |
| Moteur de A | Lire `.text` au lieu de la chaîne. Le moteur n'est pas encore codé | A |
| `gateway/main.py` (branche `chore/docker-cd`) | Une ligne : `.text` | B |
| `eval/simulate.py` | Ajouter `session_id` à `Dialogue` (déjà présent dans l'état) | C |

## Questions ouvertes

- Équipe B (Aguira) : que fait `/chat` après une `ProviderError` ? Proposition :
  repli sur le SLM si l'appel API échoue, question de secours si le SLM échoue.
- Équipe C : le journal en fichier JSONL vous convient-il, ou préférez-vous un
  accès HTTP (par exemple `GET /sessions/{id}/cost`) ?
- Équipe C : `slm_only_fix_rate` se divise-t-il par toutes les sessions ou
  par les sessions résolues ? La RFC 002 laisse les deux lectures possibles.
- Tous : devise USD ou EUR pour `amount` ?

## Approbations
- [ ] Équipe A :
- [ ] Équipe B :
- [ ] Équipe C :
- [ ] Enseignant :
