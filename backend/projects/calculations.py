"""Расчёты загрузки и маржи. Без Django, чтобы тестировать отдельно."""
from datetime import timedelta

from common.numbers import HUNDRED, ZERO, round2, to_decimal


def working_days(start, end):
    """Число будних дней в периоде, обе границы включены.

    Праздники не учитываем: производственного календаря в системе пока нет.
    Это известное ограничение, оно описано в docs/requirements.md.
    """
    if end < start:
        return 0
    days = (end - start).days + 1
    count = 0
    for offset in range(days):
        if (start + timedelta(days=offset)).weekday() < 5:
            count += 1
    return count


def available_hours(start, end, hours_per_day):
    return to_decimal(hours_per_day) * working_days(start, end)


def utilization(billable_hours, available):
    """Загрузка: оплачиваемые часы / доступные часы, в процентах.

    Если доступного времени нет (пустой период), возвращаем None,
    а не 0: ноль означал бы «сидел без дела».
    """
    billable_hours, available = to_decimal(billable_hours), to_decimal(available)
    if available <= ZERO:
        return None
    return round2(billable_hours / available * HUNDRED)


def margin_percent(revenue, cost):
    """Маржинальность: (выручка - затраты) / выручка, в процентах.

    Без выручки процент не определён, возвращаем None.
    """
    revenue, cost = to_decimal(revenue), to_decimal(cost)
    if revenue <= ZERO:
        return None
    return round2((revenue - cost) / revenue * HUNDRED)
