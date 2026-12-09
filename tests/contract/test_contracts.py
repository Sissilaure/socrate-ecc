import pytest
from pydantic import ValidationError

from contracts.fake_provider import FakeProvider
from contracts.provider import Provider
from contracts.types import Message, State, Turn


def test_fake_provider_respects_provider():
    assert isinstance(FakeProvider(), Provider)


def test_fake_provider_is_deterministic():
    assert FakeProvider().generate("abc") == FakeProvider().generate("abc")


def test_fake_provider_returns_a_question():
    assert FakeProvider().generate("abc").endswith("?")


def test_state_survives_json_round_trip():
    message = Message(role="student", content="help")
    state = State(session_id="s1", code="x = 1", tests="assert x", messages=[message])
    assert State.model_validate_json(state.model_dump_json()) == state


def test_state_accepts_the_dict_built_by_team_c():
    state = State.model_validate(
        {
            "session_id": "eval-1",
            "code": "x = 1",
            "tests": "assert x",
            "messages": [{"role": "student", "content": "help"}],
        }
    )
    assert state.hint_level == 1


@pytest.mark.parametrize("level", [0, 5])
def test_hint_level_stays_between_1_and_4(level):
    with pytest.raises(ValidationError):
        Turn(question="Why?", hint_level=level)


def test_leak_score_is_normalised():
    with pytest.raises(ValidationError):
        Turn(question="Why?", hint_level=1, leak_score=1.5)
