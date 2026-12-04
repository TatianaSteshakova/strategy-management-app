"""Сводки для панелей. Здесь запросы к базе и сборка чисел в словарь."""
from collections import Counter
from decimal import Decimal

from django.db.models import Sum

from common.numbers import ZERO, round2
from projects.calculations import available_hours, margin_percent, utilization
from projects.models import Employee, FinanceEntry, TimeEntry
from strategy.models import Goal
from strategy.services import goal_summary


def goals_overview(today=None):
    """Сколько целей в каждом статусе и средний прогресс."""
    counter = Counter()
    progresses = []
    for goal in Goal.objects.prefetch_related("key_results"):
        info = goal_summary(goal, today)
        counter[info["status"]] += 1
        if info["progress"] is not None:
            progresses.append(info["progress"])
    average = round2(sum(progresses, ZERO) / len(progresses)) if progresses else None
    return {"by_status": dict(counter), "average_progress": average, "total": sum(counter.values())}


def utilization_report(start, end, with_people=False):
    """Загрузка по компании. Данные по людям отдаём только по запросу.

    Аналитику персональные значения не нужны, ему хватает агрегата
    (принцип минимизации персональных данных).
    """
    employees = list(Employee.objects.filter(is_active=True))
    hours = {
        row["employee"]: row["total"]
        for row in TimeEntry.objects.filter(date__range=(start, end), billable=True)
        .order_by()
        .values("employee")
        .annotate(total=Sum("hours"))
    }
    total_billable = ZERO
    total_available = ZERO
    people = []
    for emp in employees:
        billable = round2(hours.get(emp.id) or ZERO)
        available = round2(available_hours(start, end, emp.hours_per_day))
        total_billable += billable
        total_available += available
        if with_people:
            people.append(
                {
                    "employee": emp.full_name,
                    "billable_hours": billable,
                    "available_hours": available,
                    "utilization": utilization(billable, available),
                }
            )
    result = {
        "period": [start, end],
        "billable_hours": round2(total_billable),
        "available_hours": round2(total_available),
        "utilization": utilization(total_billable, total_available),
        "employees_count": len(employees),
    }
    if with_people:
        result["people"] = people
    return result


def _sum_kind(queryset, kind):
    value = queryset.filter(kind=kind).aggregate(total=Sum("amount"))["total"]
    # SQLite отдаёт сумму без нулей после запятой, PostgreSQL — с ними,
    # поэтому приводим к одному виду здесь
    return round2(value if value is not None else Decimal("0"))


def project_margins(start, end, projects_qs):
    """Выручка, затраты и маржа по каждому проекту из переданного набора."""
    rows = []
    for project in projects_qs:
        entries = FinanceEntry.objects.filter(project=project, date__range=(start, end))
        revenue = _sum_kind(entries, FinanceEntry.Kind.REVENUE)
        cost = _sum_kind(entries, FinanceEntry.Kind.COST)
        rows.append(
            {
                "project": project.name,
                "revenue": revenue,
                "cost": cost,
                "profit": revenue - cost,
                "margin_percent": margin_percent(revenue, cost),
            }
        )
    return rows
