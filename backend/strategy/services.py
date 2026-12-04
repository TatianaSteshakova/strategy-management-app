from decimal import Decimal

from django.conf import settings
from django.utils import timezone

from .calculations import expected_progress, goal_progress, goal_status, key_result_progress


def key_result_percent(key_result):
    return key_result_progress(
        key_result.start_value, key_result.target_value, key_result.current_value
    )


def goal_summary(goal, today=None):
    """Прогресс, ожидаемый прогресс и статус цели."""
    today = today or timezone.localdate()
    percents = [key_result_percent(kr) for kr in goal.key_results.all()]
    progress = goal_progress(percents)
    expected = expected_progress(goal.period_start, goal.period_end, today)
    status = goal_status(
        progress,
        expected,
        Decimal(settings.STRATEGY_AT_RISK_GAP),
        Decimal(settings.STRATEGY_OFF_TRACK_GAP),
    )
    return {"progress": progress, "expected": expected, "status": status}
