from datetime import date
from decimal import Decimal

import pytest

from projects.models import Employee, FinanceEntry, Project, TimeEntry

pytestmark = pytest.mark.django_db

# 2026-03-02 — понедельник, 2026-03-06 — пятница: пять рабочих дней
PERIOD = "?from=2026-03-02&to=2026-03-06"


@pytest.fixture
def data(manager):
    project = Project.objects.create(name="Проект А", manager=manager, start_date=date(2026, 1, 1))
    FinanceEntry.objects.create(project=project, kind="revenue", amount=Decimal("500000"), date=date(2026, 3, 3))
    FinanceEntry.objects.create(project=project, kind="cost", amount=Decimal("340000"), date=date(2026, 3, 4))
    # запись вне периода не должна попасть в расчёт
    FinanceEntry.objects.create(project=project, kind="cost", amount=Decimal("999999"), date=date(2026, 4, 1))
    employee = Employee.objects.create(full_name="Сотрудник Один", hours_per_day=Decimal("8"))
    TimeEntry.objects.create(employee=employee, project=project, date=date(2026, 3, 3), hours=Decimal("30"), billable=True)
    TimeEntry.objects.create(employee=employee, project=project, date=date(2026, 3, 4), hours=Decimal("5"), billable=False)
    return project


def test_margins_for_period(director_client, data):
    rows = director_client.get("/api/reports/project-margins/" + PERIOD).data
    assert len(rows) == 1
    assert rows[0]["margin_percent"] == "32.00"
    assert rows[0]["profit"] == "160000.00"


def test_utilization_counts_only_billable_hours(director_client, data):
    resp = director_client.get("/api/reports/utilization/" + PERIOD).data
    assert resp["billable_hours"] == "30.00"
    assert resp["available_hours"] == "40.00"
    assert resp["utilization"] == "75.00"


def test_director_sees_people_but_analyst_does_not(director_client, analyst_client, data):
    assert "people" in director_client.get("/api/reports/utilization/" + PERIOD).data
    analyst_data = analyst_client.get("/api/reports/utilization/" + PERIOD).data
    assert "people" not in analyst_data
    assert "Сотрудник Один" not in str(analyst_data)


def test_dashboard_content_depends_on_role(director_client, manager_client, analyst_client, data):
    director = director_client.get("/api/reports/dashboard/" + PERIOD).data
    assert {"goals", "utilization", "margins"} <= set(director)

    analyst = analyst_client.get("/api/reports/dashboard/" + PERIOD).data
    assert "margins" not in analyst
    assert "utilization" in analyst

    manager = manager_client.get("/api/reports/dashboard/" + PERIOD).data
    assert "margins" not in manager
    assert "utilization" not in manager


def test_manager_margins_only_for_own_projects(manager_client, other_manager, data):
    Project.objects.create(name="Чужой", manager=other_manager, start_date=date(2026, 1, 1))
    rows = manager_client.get("/api/reports/project-margins/" + PERIOD).data
    assert [row["project"] for row in rows] == ["Проект А"]


def test_bad_dates_return_400(director_client):
    assert director_client.get("/api/reports/dashboard/?from=вчера").status_code == 400
    assert director_client.get("/api/reports/dashboard/?from=2026-03-06&to=2026-03-02").status_code == 400


def test_utilization_without_employees_is_none(director_client):
    resp = director_client.get("/api/reports/utilization/" + PERIOD).data
    assert resp["utilization"] is None
