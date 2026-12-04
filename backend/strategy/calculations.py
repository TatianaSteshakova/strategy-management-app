"""Расчёты по целям. Чистые функции без Django, чтобы их легко тестировать."""
from decimal import Decimal

from common.numbers import HUNDRED, ZERO, round2, to_decimal


class GoalStatus:
    NO_DATA = "no_data"        # у цели нет ключевых результатов
    ACHIEVED = "achieved"      # выполнена
    ON_TRACK = "on_track"      # идёт по плану
    AT_RISK = "at_risk"        # заметное отставание
    OFF_TRACK = "off_track"    # сильное отставание


# какие переходы статуса инициативы разрешены
ALLOWED_TRANSITIONS = {
    "planned": {"in_progress", "cancelled"},
    "in_progress": {"done", "cancelled"},
    "done": set(),
    "cancelled": set(),
}


def key_result_progress(start, target, current):
    """Выполнение ключевого результата в процентах от 0 до 100.

    Работает и для показателей, которые нужно уменьшить (доля возвратов
    с 20% до 10%): знак разности start -> target сокращается в формуле.
    """
    start, target, current = to_decimal(start), to_decimal(target), to_decimal(current)
    if target == start:
        return HUNDRED if current >= target else ZERO
    share = (current - start) / (target - start) * HUNDRED
    return round2(min(max(share, ZERO), HUNDRED))


def goal_progress(percents):
    """Средний процент по ключевым результатам. Без результатов — None."""
    percents = list(percents)
    if not percents:
        return None
    return round2(sum(percents, ZERO) / len(percents))


def expected_progress(period_start, period_end, today):
    """Какая доля периода цели уже прошла (в процентах)."""
    if period_end <= period_start:
        return HUNDRED if today >= period_end else ZERO
    if today <= period_start:
        return ZERO
    if today >= period_end:
        return HUNDRED
    passed = (today - period_start).days
    total = (period_end - period_start).days
    return round2(Decimal(passed) / Decimal(total) * HUNDRED)


def goal_status(progress, expected, at_risk_gap=Decimal("10"), off_track_gap=Decimal("25")):
    """Статус цели по отставанию факта от ожидаемого хода периода."""
    if progress is None:
        return GoalStatus.NO_DATA
    if progress >= HUNDRED:
        return GoalStatus.ACHIEVED
    gap = expected - progress
    if gap <= at_risk_gap:
        return GoalStatus.ON_TRACK
    if gap <= off_track_gap:
        return GoalStatus.AT_RISK
    return GoalStatus.OFF_TRACK


def can_move(old_status, new_status):
    """Можно ли перевести инициативу из old_status в new_status."""
    if old_status == new_status:
        return True
    return new_status in ALLOWED_TRANSITIONS.get(old_status, set())
