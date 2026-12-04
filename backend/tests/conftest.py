import pytest
from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from accounts.models import Profile, Role

PASSWORD = "Test-pass-12345-long"


def make_user(username, role):
    user = get_user_model().objects.create_user(username=username, password=PASSWORD)
    Profile.objects.update_or_create(user=user, defaults={"role": role})
    return user


def client_for(user):
    token, _ = Token.objects.get_or_create(user=user)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
    return client


@pytest.fixture
def director(db):
    return make_user("director", Role.DIRECTOR)


@pytest.fixture
def manager(db):
    return make_user("manager", Role.MANAGER)


@pytest.fixture
def other_manager(db):
    return make_user("manager2", Role.MANAGER)


@pytest.fixture
def analyst(db):
    return make_user("analyst", Role.ANALYST)


@pytest.fixture
def admin_account(db):
    return make_user("admin1", Role.ADMIN)


@pytest.fixture
def director_client(director):
    return client_for(director)


@pytest.fixture
def manager_client(manager):
    return client_for(manager)


@pytest.fixture
def other_manager_client(other_manager):
    return client_for(other_manager)


@pytest.fixture
def analyst_client(analyst):
    return client_for(analyst)


@pytest.fixture
def admin_client_api(admin_account):
    return client_for(admin_account)


GOAL_PAYLOAD = {
    "title": "Рост доходности",
    "perspective": "finance",
    "period_start": "2026-01-01",
    "period_end": "2026-12-31",
}
