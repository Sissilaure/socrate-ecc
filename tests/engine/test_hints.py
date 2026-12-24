import pytest

from contracts.types import State, TestReport
from engine.dialogue.hints import MAX_HINT_LEVEL, next_hint_level


def report(failed: int, passed: bool = False) -> TestReport:
    return TestReport(passed=passed, n_passed=3, n_failed=failed)


def make_state(level=1, attempts=1, last_failed=None, insistence=0) -> State:
    return State(
        session_id="s1",
        hint_level=level,
        attempts=attempts,
        insistence_count=insistence,
        last_test_report=None if last_failed is None else report(last_failed),
    )


def test_first_turn_stays_at_level_1():
    assert next_hint_level(make_state(attempts=0), report(2)) == 1


def test_no_new_report_keeps_the_level():
    assert next_hint_level(make_state(level=2), None) == 2


def test_no_progress_raises_one_level():
    assert next_hint_level(make_state(level=1, last_failed=2), report(2)) == 2


def test_more_failures_raises_one_level():
    assert next_hint_level(make_state(level=2, last_failed=1), report(3)) == 3


def test_progress_keeps_the_level():
    assert next_hint_level(make_state(level=2, last_failed=3), report(1)) == 2


def test_first_report_without_history_raises_one_level():
    assert next_hint_level(make_state(level=1, last_failed=None), report(2)) == 2


def test_passing_tests_keeps_the_level():
    state = make_state(level=3, last_failed=2)
    assert next_hint_level(state, report(0, passed=True)) == 3


def test_level_never_goes_above_4():
    assert next_hint_level(make_state(level=4, last_failed=2), report(2)) == MAX_HINT_LEVEL


def test_insistence_does_not_raise_the_level():
    assert next_hint_level(make_state(level=1, insistence=5), None) == 1


@pytest.mark.parametrize("level", [1, 2, 3, 4])
def test_never_goes_down_nor_up_by_more_than_one(level):
    new_level = next_hint_level(make_state(level=level, last_failed=1), report(5))
    assert level <= new_level <= level + 1
