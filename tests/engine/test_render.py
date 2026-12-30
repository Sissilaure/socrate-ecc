import pytest

from contracts.types import ErrorReport, Message, State, TestReport
from engine.prompting.render import render_prompt

PROFILES = ["slm", "api"]


def make_state(**kwargs) -> State:
    return State(session_id="s1", code="def f(x):\n    return x - 1", **kwargs)


@pytest.mark.parametrize("profile", PROFILES)
@pytest.mark.parametrize("level", [1, 2, 3, 4])
def test_level_code_and_message_are_included(profile, level):
    state = make_state()
    prompt = render_prompt(profile, state, "Pourquoi ça échoue ?", level)
    assert f"NIVEAU D'INDICE : {level} sur 4" in prompt
    assert state.code in prompt
    assert "Pourquoi ça échoue ?" in prompt


@pytest.mark.parametrize("profile, level", [("slm", 0), ("slm", 5), ("gpt", 1)])
def test_invalid_arguments(profile, level):
    with pytest.raises(ValueError):
        render_prompt(profile, make_state(), "aide", level)


@pytest.mark.parametrize("profile", PROFILES)
def test_history_keeps_last_six_messages(profile):
    messages = [Message(role="student", content=f"msg-{i}") for i in range(8)]
    prompt = render_prompt(profile, make_state(messages=messages), "aide", 1)
    assert "msg-1" not in prompt
    assert all(f"msg-{i}" in prompt for i in range(2, 8))


@pytest.mark.parametrize("profile", PROFILES)
def test_report_and_diagnosis(profile):
    report = TestReport(passed=False, n_passed=0, n_failed=1, error_output="x" * 5000 + "FIN")
    error = ErrorReport(error_type="logic", line=2, message="résultat inattendu")
    state = make_state(last_test_report=report)
    prompt = render_prompt(profile, state, "aide", 2, error)
    assert "FIN" in prompt and "x" * 5000 not in prompt
    assert "résultat inattendu" in prompt


def test_deterministic_and_dollar_signs_kept():
    state = make_state()
    first = render_prompt("api", state, "prix en $code", 1)
    assert first == render_prompt("api", state, "prix en $code", 1)
    assert "prix en $code" in first