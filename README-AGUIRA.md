# Aguira — Gateway SOCRATE (working implementation)

## Important limitations
- The staff's JSON `/chat` schema and the Team A Engine/TestReport contract were not available. `ChatRequest`, `ChatResponse`, and `RoutingUpdate` are **provisional**, not certified to match the course contract.
- The current `FakeProvider` can be used for end-to-end stub checks. The real Team A engine is not yet integrated.
- API integration awaits Alfred's `ApiProvider`. A stub is used only in the tests.
- `PATCH /sessions/{id}/routing` is a **development-only route** to simulate a TestReport. Remove/secure it before any public deployment and wire trusted Team A results instead.
- Config is JSON rather than YAML to avoid an extra dependency; the professor requires a versioned rule and k, not specifically YAML.
- No model cost logging here: Alfred owns costs, and the integration contract must be agreed.

## Install (from the repository root)
```bash
python -m pip install -r requirements-aguira.txt
```

## Start (from the repository root)
```bash
python -m uvicorn gateway.main:app --reload
```
Open `http://127.0.0.1:8000/docs` to test HTTP endpoints.

## Tests (from the repository root)
```bash
python -m pytest tests/test_gateway_aguira.py -q
```

## Files to place in the existing Git repository
- `gateway/__init__.py`
- `gateway/main.py`
- `gateway/storage.py`
- `gateway/router/__init__.py`
- `gateway/router/escalation.py`
- `gateway/router/config.json`
- `tests/test_gateway_aguira.py`
- `requirements-aguira.txt`

The existing `contracts/provider.py` and `contracts/fake_provider.py` must be present to run the code. **Do not invent or overwrite them.** Retrieve the PR branch or have its author merge after review/checks.

## Hand-off needs
1. Official `/chat` JSON request/response contract.
2. Engine.respond signature and TestReport fields from Team A.
3. Actual OllamaProvider and ApiProvider from Sylviane/Alfred.
4. Agreed latency/cost record format from Alfred and Team C.
