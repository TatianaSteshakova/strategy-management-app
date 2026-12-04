from datetime import date
from decimal import Decimal

from strategy.calculations import (
    GoalStatus,
    can_move,
    expected_progress,
    goal_progress,
    goal_status,
    key_result_progress,
)

D = Decimal


def test_progress_growing_indicator():
    # маржа выросла с 20 до 27 при цели 35: 7 из 15
    assert key_result_progress(20, 35, 27) == D("46.67")


def test_progress_for_indicator_that_must_decrease():
    # доля возвратов должна упасть с 20 до 10, сейчас 15
    assert key_result_progress(20, 10, 15) == D("50.00")


def test_progress_is_clamped():
    assert key_result_progress(0, 10, 15) == D("100.00")
    assert key_result_progress(5, 10, 1) == D("0.00")


def test_progress_when_start_equals_target():
    assert key_result_progress(10, 10, 10) == D("100")
    assert key_result_progress(10, 10, 9) == D("0")


def test_goal_progress_average_and_empty():
    assert goal_progress([D("40"), D("60")]) == D("50.00")
    assert goal_progress([]) is None


def test_expected_progress_middle_of_period():
    assert expected_progress(date(2026, 1, 1), date(2026, 1, 11), date(2026, 1, 6)) == D("50.00")


def test_expected_progress_before_and_after_period():
    start, end = date(2026, 1, 1), date(2026, 3, 1)
    assert expected_progress(start, end, date(2025, 12, 1)) == D("0")
    assert expected_progress(start, end, date(2026, 6, 1)) == D("100")


def test_goal_status_levels():
    expected = D("50")
    assert goal_status(None, expected) == GoalStatus.NO_DATA
    assert goal_status(D("100"), expected) == GoalStatus.ACHIEVED
    assert goal_status(D("45"), expected) == GoalStatus.ON_TRACK    # отставание 5
    assert goal_status(D("40"), expected) == GoalStatus.ON_TRACK    # ровно 10 ещё допустимо
    assert goal_status(D("30"), expected) == GoalStatus.AT_RISK     # отставание 20
    assert goal_status(D("10"), expected) == GoalStatus.OFF_TRACK   # отставание 40


def test_goal_ahead_of_schedule_is_on_track():
    assert goal_status(D("80"), D("50")) == GoalStatus.ON_TRACK


def test_initiative_transitions():
    assert can_move("planned", "in_progress")
    assert can_move("in_progress", "done")
    assert can_move("planned", "planned")
    assert not can_move("planned", "done")
    assert not can_move("done", "in_progress")
    assert not can_move("cancelled", "planned")
