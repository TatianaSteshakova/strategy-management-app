from datetime import date
from decimal import Decimal

from projects.calculations import (
    available_hours,
    margin_percent,
    utilization,
    working_days,
)

D = Decimal


def test_working_days_full_week():
    # 2026-03-02 — понедельник
    assert working_days(date(2026, 3, 2), date(2026, 3, 6)) == 5


def test_working_days_weekend_only():
    assert working_days(date(2026, 3, 7), date(2026, 3, 8)) == 0


def test_working_days_week_with_weekend():
    assert working_days(date(2026, 3, 2), date(2026, 3, 8)) == 5


def test_working_days_reversed_period():
    assert working_days(date(2026, 3, 6), date(2026, 3, 2)) == 0


def test_available_hours():
    assert available_hours(date(2026, 3, 2), date(2026, 3, 6), D("8")) == D("40")


def test_utilization():
    assert utilization(D("30"), D("40")) == D("75.00")


def test_utilization_can_exceed_100():
    # переработка — это нормальный результат, а не ошибка расчёта
    assert utilization(D("45"), D("40")) == D("112.50")


def test_utilization_without_available_time_is_none():
    assert utilization(D("10"), D("0")) is None


def test_margin():
    assert margin_percent(D("500000"), D("340000")) == D("32.00")


def test_margin_negative():
    assert margin_percent(D("100"), D("150")) == D("-50.00")


def test_margin_without_revenue_is_none():
    assert margin_percent(D("0"), D("100")) is None
