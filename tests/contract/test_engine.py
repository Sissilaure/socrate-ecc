from contracts.engine import Engine
from contracts.fake_provider import FakeProvider
from contracts.types import Message, Turn
from engine.dialogue.state import new_session_id, new_state
from engine.engine import SocraticEngine


def make_engine():
    return SocraticEngine(FakeProvider())


def test_engine_respects_the_contract():
    assert isinstance(make_engine(), Engine)


def test_respond_returns_a_turn_with_a_question():
    turn = make_engine().respond(new_state("x = 1", "assert x"), "Je ne comprends pas")
    assert isinstance(turn, Turn)
    assert turn.question.endswith("?")
    assert turn.hint_level == 1


def test_hint_level_rises_each_turn_and_stops_at_4():
    engine = make_engine()
    state = new_state()
    levels = []
    for _ in range(6):
        turn = engine.respond(state, "aide-moi")
        levels.append(turn.hint_level)
        state.messages += [
            Message(role="student", content="aide-moi"),
            Message(role="tutor", content=turn.question),
        ]
    assert levels == [1, 2, 3, 4, 4, 4]


def test_respond_is_deterministic():
    state = new_state("x = 1")
    assert make_engine().respond(state, "a") == make_engine().respond(state, "a")


def test_respond_does_not_modify_the_state():
    state = new_state("x = 1")
    before = state.model_dump()
    make_engine().respond(state, "a")
    assert state.model_dump() == before


def test_respond_accepts_the_dict_built_by_team_c():
    turn = make_engine().respond(
        {"session_id": "eval-1", "code": "x", "tests": "t", "messages": []}, "Vite !"
    )
    assert turn.hint_level == 1


def test_session_ids_are_unique():
    ids = {new_session_id() for _ in range(1000)}
    assert len(ids) == 1000


def test_new_state_starts_clean():
    state = new_state("x = 1", "assert x")
    assert (state.code, state.tests) == ("x = 1", "assert x")
    assert state.messages == []
    assert state.hint_level == 1
