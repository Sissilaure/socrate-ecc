"""Tests du coût des appels, du journal et de session_cost."""

import json
import logging

import pytest

from gateway.costs import (
    PRICING_PATH,
    CallLog,
    Cost,
    Price,
    call_cost,
    load_pricing,
    session_cost,
)

PRICING = {"model-api": Price(input=1.0, output=4.0)}


@pytest.fixture
def log(tmp_path):
    return CallLog(tmp_path / "logs" / "calls.jsonl", pricing=PRICING)


def record(log, **overrides):
    fields = {
        "session_id": "s1",
        "turn_index": 0,
        "profile": "api",
        "model": "model-api",
        "tokens_in": 1_000_000,
        "tokens_out": 500_000,
        "latency_ms": 1200.0,
    }
    fields.update(overrides)
    return log.record(**fields)


def test_versioned_pricing_file_is_valid():
    prices = load_pricing(PRICING_PATH)
    assert "gemini-2.5-flash" in prices
    assert all(p.input >= 0 and p.output >= 0 for p in prices.values())


def test_call_cost_uses_price_per_million_tokens():
    assert call_cost("model-api", 1_000_000, 500_000, pricing=PRICING) == pytest.approx(3.0)
    assert call_cost("model-api", 78, 16, pricing=PRICING) == pytest.approx(0.000142)


def test_local_model_costs_nothing():
    assert call_cost("qwen3.5:2b-q4_K_M", 10_000, 10_000, profile="slm", pricing=PRICING) == 0.0


def test_unknown_api_model_costs_zero_with_warning(caplog):
    with caplog.at_level(logging.WARNING):
        assert call_cost("inconnu", 100, 100, pricing=PRICING) == 0.0
    assert "pricing.toml" in caplog.text


def test_record_writes_one_json_line_per_call(log):
    record(log, turn_index=0)
    record(log, turn_index=1, escalated=True)
    lines = log.path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    first = json.loads(lines[0])
    assert set(first) == {
        "ts",
        "session_id",
        "turn_index",
        "purpose",
        "profile",
        "model",
        "escalated",
        "regenerated",
        "latency_ms",
        "tokens_in",
        "tokens_out",
        "cost",
        "error",
    }
    assert first["ts"].endswith("+00:00")
    assert first["purpose"] == "tutor"
    assert first["cost"] == pytest.approx(3.0)
    assert first["error"] is None
    assert json.loads(lines[1])["escalated"] is True


def test_failed_call_is_logged_with_its_error(log):
    entry = record(log, tokens_in=0, tokens_out=0, error="rate_limit")
    assert entry.error == "rate_limit"
    assert entry.cost == 0.0
    assert next(log.records()).error == "rate_limit"


def test_log_path_comes_from_environment(tmp_path, monkeypatch):
    target = tmp_path / "ailleurs.jsonl"
    monkeypatch.setenv("SOCRATE_CALLS_LOG", str(target))
    assert CallLog().path == target


def test_write_failure_does_not_raise(tmp_path, caplog):
    blocker = tmp_path / "fichier"
    blocker.write_text("pas un dossier")
    broken = CallLog(blocker / "calls.jsonl", pricing=PRICING)
    with caplog.at_level(logging.WARNING):
        entry = record(broken)
    assert entry.cost == pytest.approx(3.0)
    assert "impossible" in caplog.text


def test_session_cost_sums_tutor_calls_including_regenerations(log):
    record(log, session_id="s1", tokens_in=1_000_000, tokens_out=0)
    record(log, session_id="s1", tokens_in=0, tokens_out=1_000_000, regenerated=True)
    record(log, session_id="s1", profile="slm", model="qwen", tokens_in=500, tokens_out=50)
    record(log, session_id="s1", purpose="judge", tokens_in=9_000_000, tokens_out=0)
    record(log, session_id="s2", tokens_in=1_000_000, tokens_out=0)
    cost = session_cost("s1", log)
    assert (cost.tokens_in, cost.tokens_out) == (1_000_500, 1_000_050)
    assert cost.amount == pytest.approx(5.0)


def test_session_cost_of_unknown_session_is_zero(log):
    assert session_cost("absente", log) == Cost()


def test_unreadable_lines_are_skipped(log, caplog):
    record(log)
    with open(log.path, "a", encoding="utf-8") as f:
        f.write("pas du json\n\n")
    record(log, turn_index=1)
    with caplog.at_level(logging.WARNING):
        assert [e.turn_index for e in log.records()] == [0, 1]
    assert "ligne 2" in caplog.text
