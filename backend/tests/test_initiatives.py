import pytest

from tests.conftest import GOAL_PAYLOAD

pytestmark = pytest.mark.django_db


@pytest.fixture
def initiative(director_client, manager):
    goal = director_client.post("/api/goals/", GOAL_PAYLOAD, format="json").data
    resp = director_client.post(
        "/api/initiatives/",
        {"goal": goal["id"], "title": "Запуск панели", "responsible": manager.id},
        format="json",
    )
    assert resp.status_code == 201
    return resp.data


def test_cannot_skip_status(director_client, initiative):
    url = f"/api/initiatives/{initiative['id']}/"
    resp = director_client.patch(url, {"status": "done", "version": 1}, format="json")
    assert resp.status_code == 400


def test_normal_flow_of_statuses(director_client, initiative):
    url = f"/api/initiatives/{initiative['id']}/"
    first = director_client.patch(url, {"status": "in_progress", "version": 1}, format="json")
    assert first.status_code == 200
    second = director_client.patch(url, {"status": "done", "version": 2}, format="json")
    assert second.status_code == 200
    # из завершённого назад пути нет
    back = director_client.patch(url, {"status": "in_progress", "version": 3}, format="json")
    assert back.status_code == 400


def test_responsible_manager_can_change_status(manager_client, initiative):
    url = f"/api/initiatives/{initiative['id']}/"
    resp = manager_client.patch(url, {"status": "in_progress", "version": 1}, format="json")
    assert resp.status_code == 200


def test_manager_cannot_change_other_fields(manager_client, initiative):
    url = f"/api/initiatives/{initiative['id']}/"
    resp = manager_client.patch(url, {"title": "Подмена", "version": 1}, format="json")
    assert resp.status_code == 403


def test_foreign_manager_cannot_change_status(other_manager_client, initiative):
    url = f"/api/initiatives/{initiative['id']}/"
    resp = other_manager_client.patch(url, {"status": "in_progress", "version": 1}, format="json")
    assert resp.status_code == 403


def test_manager_cannot_create_or_delete(manager_client, initiative):
    payload = {"goal": initiative["goal"], "title": "Своя инициатива"}
    assert manager_client.post("/api/initiatives/", payload, format="json").status_code == 403
    assert manager_client.delete(f"/api/initiatives/{initiative['id']}/").status_code == 403


def test_new_initiative_cannot_start_as_done(director_client):
    goal = director_client.post("/api/goals/", GOAL_PAYLOAD, format="json").data
    payload = {"goal": goal["id"], "title": "Сразу готово", "status": "done"}
    assert director_client.post("/api/initiatives/", payload, format="json").status_code == 400
