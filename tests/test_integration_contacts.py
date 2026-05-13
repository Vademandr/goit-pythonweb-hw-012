"""Integration tests for /api/contacts routes."""

from datetime import date
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.services.auth import create_access_token
from tests.conftest import make_contact, make_user


@pytest.fixture
async def ac():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


CONTACT_PAYLOAD = {
    "first_name": "Jane",
    "last_name": "Smith",
    "email": "jane@example.com",
    "phone": "+1234567890",
    "birthday": "1990-06-15",
}


@pytest.fixture
def user():
    return make_user()


@pytest.fixture
def token(user):
    return create_access_token(user.email)


@pytest.mark.asyncio
async def test_list_contacts(ac, user, token):
    contacts = [make_contact(), make_contact(id=2)]
    with patch("src.repository.users.get_user_by_email", return_value=user):
        with patch("src.services.redis_service.cache_get", return_value=None):
            with patch("src.services.redis_service.cache_set", return_value=None):
                with patch("src.api.contacts.repo.get_contacts", return_value=contacts):
                    response = await ac.get("/api/contacts/", headers=auth_headers(token))

    assert response.status_code == 200
    assert len(response.json()) == 2


@pytest.mark.asyncio
async def test_list_contacts_unauthenticated(ac):
    response = await ac.get("/api/contacts/")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_contact_found(ac, user, token):
    contact = make_contact()
    with patch("src.repository.users.get_user_by_email", return_value=user):
        with patch("src.services.redis_service.cache_get", return_value=None):
            with patch("src.services.redis_service.cache_set", return_value=None):
                with patch("src.api.contacts.repo.get_contact", return_value=contact):
                    response = await ac.get("/api/contacts/1", headers=auth_headers(token))

    assert response.status_code == 200
    assert response.json()["id"] == 1


@pytest.mark.asyncio
async def test_get_contact_not_found(ac, user, token):
    with patch("src.repository.users.get_user_by_email", return_value=user):
        with patch("src.services.redis_service.cache_get", return_value=None):
            with patch("src.services.redis_service.cache_set", return_value=None):
                with patch("src.api.contacts.repo.get_contact", return_value=None):
                    response = await ac.get("/api/contacts/999", headers=auth_headers(token))

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_contact_success(ac, user, token):
    new_contact = make_contact()
    with patch("src.repository.users.get_user_by_email", return_value=user):
        with patch("src.services.redis_service.cache_get", return_value=None):
            with patch("src.services.redis_service.cache_set", return_value=None):
                with patch("src.api.contacts.repo.create_contact", return_value=new_contact):
                    response = await ac.post(
                        "/api/contacts/", json=CONTACT_PAYLOAD, headers=auth_headers(token)
                    )

    assert response.status_code == 201


@pytest.mark.asyncio
async def test_create_contact_unauthenticated(ac):
    response = await ac.post("/api/contacts/", json=CONTACT_PAYLOAD)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_update_contact_success(ac, user, token):
    contact = make_contact()
    with patch("src.repository.users.get_user_by_email", return_value=user):
        with patch("src.services.redis_service.cache_get", return_value=None):
            with patch("src.services.redis_service.cache_set", return_value=None):
                with patch("src.api.contacts.repo.update_contact", return_value=contact):
                    response = await ac.put(
                        "/api/contacts/1", json=CONTACT_PAYLOAD, headers=auth_headers(token)
                    )

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_update_contact_not_found(ac, user, token):
    with patch("src.repository.users.get_user_by_email", return_value=user):
        with patch("src.services.redis_service.cache_get", return_value=None):
            with patch("src.services.redis_service.cache_set", return_value=None):
                with patch("src.api.contacts.repo.update_contact", return_value=None):
                    response = await ac.put(
                        "/api/contacts/999", json=CONTACT_PAYLOAD, headers=auth_headers(token)
                    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_contact_success(ac, user, token):
    contact = make_contact()
    with patch("src.repository.users.get_user_by_email", return_value=user):
        with patch("src.services.redis_service.cache_get", return_value=None):
            with patch("src.services.redis_service.cache_set", return_value=None):
                with patch("src.api.contacts.repo.remove_contact", return_value=contact):
                    response = await ac.delete("/api/contacts/1", headers=auth_headers(token))

    assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_contact_not_found(ac, user, token):
    with patch("src.repository.users.get_user_by_email", return_value=user):
        with patch("src.services.redis_service.cache_get", return_value=None):
            with patch("src.services.redis_service.cache_set", return_value=None):
                with patch("src.api.contacts.repo.remove_contact", return_value=None):
                    response = await ac.delete("/api/contacts/999", headers=auth_headers(token))

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_upcoming_birthdays(ac, user, token):
    contacts = [make_contact()]
    with patch("src.repository.users.get_user_by_email", return_value=user):
        with patch("src.services.redis_service.cache_get", return_value=None):
            with patch("src.services.redis_service.cache_set", return_value=None):
                with patch(
                    "src.api.contacts.repo.get_upcoming_birthdays", return_value=contacts
                ):
                    response = await ac.get(
                        "/api/contacts/birthdays", headers=auth_headers(token)
                    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)
