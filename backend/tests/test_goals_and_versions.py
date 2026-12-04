import pytest

from strategy.models import KeyResultSnapshot
from tests.conftest import GOAL_PAYLOAD

pytestmark = pytest.mark.django_db


def create_goal(client, **extra):
    resp = client.post("/api/goals/", {**GOAL_PAYLOAD, **extra}, format="json")
    assert resp.status_code == 201
    return resp.data


def test_second_save_with_stale_version_gets_409(director_client):
    goal = create_goal(director_client)
    url = f"/api/goals/{goal['id']}/"

    first = director_client.patch(url, {"title": "Новое название", "version": 1}, format="json")
    assert first.status_code == 200
    assert first.data["version"] == 2

    # второй руководитель всё ещё держит версию 1
    second = director_client.patch(url, {"title": "Чужая правка", "version": 1}, format="json")
    assert second.status_code == 409

    # и первая правка не потерялась
    assert director_client.get(url).data["title"] == "Новое название"


def test_update_without_version_is_rejected(director_client):
    goal = create_goal(director_client)
    resp = director_client.patch(f"/api/goals/{goal['id']}/", {"title": "Без версии"}, format="json")
    assert resp.status_code == 400


def test_period_must_not_be_reversed(director_client):
    payload = {**GOAL_PAYLOAD, "period_start": "2026-12-31", "period_end": "2026-01-01"}
    assert director_client.post("/api/goals/", payload, format="json").status_code == 400


def test_goal_status_is_calculated_from_key_results(director_client):
    # период давно закончился, поэтому ожидаемый прогресс равен 100%
    goal = create_goal(director_client, period_start="2000-01-01", period_end="2000-12-31")
    kr = {
        "goal": goal["id"], "title": "Маржа", "start_value": "0",
        "target_value": "100", "current_value": "50",
    }
    assert director_client.post("/api/key-results/", kr, format="json").status_code == 201
    info = director_client.get(f"/api/goals/{goal['id']}/").data
    assert info["progress"] == "50.00"
    assert info["status"] == "off_track"


def test_goal_without_key_results_has_no_data_status(director_client):
    goal = create_goal(director_client)
    assert goal["status"] == "no_data"
    assert goal["progress"] is None


def test_snapshot_written_only_when_value_changes(director_client):
    goal = create_goal(director_client)
    kr = director_client.post(
        "/api/key-results/",
        {"goal": goal["id"], "title": "KR", "start_value": "0", "target_value": "10", "current_value": "1"},
        format="json",
    ).data
    assert KeyResultSnapshot.objects.count() == 1

    url = f"/api/key-results/{kr['id']}/"
    director_client.patch(url, {"title": "Переименован"}, format="json")
    assert KeyResultSnapshot.objects.count() == 1

    director_client.patch(url, {"current_value": "4"}, format="json")
    assert KeyResultSnapshot.objects.count() == 2


def test_goal_is_written_to_audit_log(director_client):
    goal = create_goal(director_client)
    director_client.delete(f"/api/goals/{goal['id']}/")
    # журнал открыт руководителю и администратору
    resp = director_client.get("/api/audit-log/")
    assert resp.status_code == 200
    actions = {row["action"] for row in resp.data["results"]}
    assert {"create", "delete"} <= actions
    deleted = [row for row in resp.data["results"] if row["action"] == "delete"][0]
    assert deleted["object_id"] == str(goal["id"])
