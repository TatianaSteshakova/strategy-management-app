from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from tests.conftest import PASSWORD

pytestmark = pytest.mark.django_db


def test_login_returns_token_and_role(director):
    resp = APIClient().post(
        "/api/auth/login/", {"username": "director", "password": PASSWORD}, format="json"
    )
    assert resp.status_code == 200
    assert resp.data["role"] == "director"
    assert resp.data["token"]


def test_login_with_wrong_password(director):
    resp = APIClient().post(
        "/api/auth/login/", {"username": "director", "password": "неверный-пароль"}, format="json"
    )
    assert resp.status_code == 400


def test_api_requires_token():
    assert APIClient().get("/api/goals/").status_code == 401


def test_me_returns_current_user(director_client):
    resp = director_client.get("/api/auth/me/")
    assert resp.status_code == 200
    assert resp.data == {"username": "director", "role": "director"}


def test_expired_token_is_rejected(director, director_client):
    Token.objects.filter(user=director).update(created=timezone.now() - timedelta(hours=48))
    assert director_client.get("/api/auth/me/").status_code == 401


def test_login_replaces_expired_token(director):
    old = Token.objects.create(user=director)
    Token.objects.filter(pk=old.pk).update(created=timezone.now() - timedelta(hours=48))
    resp = APIClient().post(
        "/api/auth/login/", {"username": "director", "password": PASSWORD}, format="json"
    )
    assert resp.status_code == 200
    assert resp.data["token"] != old.key


def test_logout_invalidates_token(director, director_client):
    assert director_client.post("/api/auth/logout/").status_code == 204
    assert director_client.get("/api/auth/me/").status_code == 401
