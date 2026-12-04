from datetime import date
from decimal import Decimal

import pytest

from projects.models import Employee, FinanceEntry, Project, TimeEntry
from tests.conftest import GOAL_PAYLOAD

pytestmark = pytest.mark.django_db


def make_project(manager, name="Проект"):
    return Project.objects.create(name=name, manager=manager, start_date=date(2026, 1, 1))


def test_analyst_cannot_create_goal(analyst_client):
    assert analyst_client.post("/api/goals/", GOAL_PAYLOAD, format="json").status_code == 403


def test_manager_cannot_create_goal(manager_client):
    assert manager_client.post("/api/goals/", GOAL_PAYLOAD, format="json").status_code == 403


def test_director_creates_goal(director_client):
    resp = director_client.post("/api/goals/", GOAL_PAYLOAD, format="json")
    assert resp.status_code == 201
    assert resp.data["version"] == 1


def test_analyst_can_read_goals(director_client, analyst_client):
    director_client.post("/api/goals/", GOAL_PAYLOAD, format="json")
    resp = analyst_client.get("/api/goals/")
    assert resp.status_code == 200
    assert len(resp.data["results"]) == 1


def test_manager_sees_only_own_projects(manager, other_manager, manager_client):
    own = make_project(manager, "Мой")
    make_project(other_manager, "Чужой")
    resp = manager_client.get("/api/projects/")
    assert [row["id"] for row in resp.data["results"]] == [own.id]


def test_manager_cannot_open_foreign_project(other_manager, manager_client):
    foreign = make_project(other_manager)
    assert manager_client.get(f"/api/projects/{foreign.id}/").status_code == 404


def test_manager_cannot_see_foreign_finance(manager, other_manager, manager_client):
    mine, foreign = make_project(manager), make_project(other_manager)
    FinanceEntry.objects.create(project=mine, kind="revenue", amount=Decimal("10"), date=date(2026, 1, 5))
    FinanceEntry.objects.create(project=foreign, kind="revenue", amount=Decimal("99"), date=date(2026, 1, 5))
    resp = manager_client.get("/api/finance/")
    assert [row["project"] for row in resp.data["results"]] == [mine.id]


def test_manager_cannot_write_finance(manager, manager_client):
    project = make_project(manager)
    payload = {"project": project.id, "kind": "revenue", "amount": "100.00", "date": "2026-01-05"}
    assert manager_client.post("/api/finance/", payload, format="json").status_code == 403


def test_finance_amount_must_be_positive(director_client, manager):
    project = make_project(manager)
    payload = {"project": project.id, "kind": "cost", "amount": "-5.00", "date": "2026-01-05"}
    assert director_client.post("/api/finance/", payload, format="json").status_code == 400


def test_analyst_has_no_access_to_finance_or_employees(analyst_client):
    assert analyst_client.get("/api/finance/").status_code == 403
    assert analyst_client.get("/api/employees/").status_code == 403


def test_manager_cannot_log_time_to_foreign_project(manager, other_manager, manager_client):
    foreign = make_project(other_manager)
    employee = Employee.objects.create(full_name="Сотрудник")
    payload = {
        "employee": employee.id, "project": foreign.id,
        "date": "2026-01-05", "hours": "4.00", "billable": True,
    }
    assert manager_client.post("/api/time-entries/", payload, format="json").status_code == 403


def test_manager_logs_time_to_own_project(manager, manager_client):
    project = make_project(manager)
    employee = Employee.objects.create(full_name="Сотрудник")
    payload = {
        "employee": employee.id, "project": project.id,
        "date": "2026-01-05", "hours": "4.00", "billable": True,
    }
    assert manager_client.post("/api/time-entries/", payload, format="json").status_code == 201
    assert TimeEntry.objects.count() == 1


def test_time_entry_hours_are_validated(manager, manager_client):
    project = make_project(manager)
    employee = Employee.objects.create(full_name="Сотрудник")
    payload = {
        "employee": employee.id, "project": project.id,
        "date": "2026-01-05", "hours": "25", "billable": True,
    }
    assert manager_client.post("/api/time-entries/", payload, format="json").status_code == 400


def test_admin_manages_users_but_not_commercial_data(admin_client_api):
    assert admin_client_api.get("/api/users/").status_code == 200
    assert admin_client_api.get("/api/finance/").status_code == 403
    assert admin_client_api.get("/api/goals/").status_code == 403


def test_admin_creates_user_with_role(admin_client_api):
    payload = {
        "username": "new_manager", "role": "manager",
        "password": "Long-enough-pass-77", "first_name": "Нов", "last_name": "Менеджер",
    }
    resp = admin_client_api.post("/api/users/", payload, format="json")
    assert resp.status_code == 201
    assert resp.data["role"] == "manager"
    assert "password" not in resp.data


def test_weak_password_is_rejected(admin_client_api):
    payload = {"username": "weak", "role": "analyst", "password": "12345"}
    assert admin_client_api.post("/api/users/", payload, format="json").status_code == 400


def test_non_admin_cannot_manage_users(director_client):
    assert director_client.get("/api/users/").status_code == 403
