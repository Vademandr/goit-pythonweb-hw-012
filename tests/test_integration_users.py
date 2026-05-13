"""Integration tests for /api/users routes."""

from io import BytesIO
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.database.models import UserRole
from src.main import app
from src.services.auth import create_access_token
from tests.conftest import make_admin, make_user


@pytest.fixture
async def ac():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_get_me_authenticated(ac):
    user = make_user()
    token = create_access_token(user.email)

    with (
        patch("src.repository.users.get_user_by_email", return_value=user),
        patch("src.services.redis_service.cache_get", return_value=None),
        patch("src.services.redis_service.cache_set", return_value=None),
    ):
        response = await ac.get("/api/users/me", headers=auth_headers(token))

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == user.email
    assert data["username"] == user.username


@pytest.mark.asyncio
async def test_get_me_unauthenticated(ac):
    response = await ac.get("/api/users/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_me_invalid_token(ac):
    response = await ac.get(
        "/api/users/me", headers={"Authorization": "Bearer invalid.token.here"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_update_avatar_as_admin(ac):
    admin = make_admin()
    token = create_access_token(admin.email)
    updated_admin = make_admin(avatar="https://cdn.example.com/new.jpg")

    with (
        patch("src.repository.users.get_user_by_email", return_value=admin),
        patch("src.services.redis_service.cache_get", return_value=None),
        patch("src.services.redis_service.cache_set", return_value=None),
        patch("src.services.redis_service.cache_delete", return_value=None),
        patch("src.api.users.upload_avatar", return_value="https://cdn.example.com/new.jpg"),
        patch("src.api.users.repo.update_avatar", return_value=updated_admin),
    ):
        response = await ac.patch(
            "/api/users/me/avatar",
            headers=auth_headers(token),
            files={"file": ("avatar.png", BytesIO(b"fake_image_bytes"), "image/png")},
        )

    assert response.status_code == 200
    assert response.json()["avatar"] == "https://cdn.example.com/new.jpg"


@pytest.mark.asyncio
async def test_update_avatar_as_user_forbidden(ac):
    user = make_user()
    token = create_access_token(user.email)

    with (
        patch("src.repository.users.get_user_by_email", return_value=user),
        patch("src.services.redis_service.cache_get", return_value=None),
        patch("src.services.redis_service.cache_set", return_value=None),
    ):
        response = await ac.patch(
            "/api/users/me/avatar",
            headers=auth_headers(token),
            files={"file": ("avatar.png", BytesIO(b"fake_image_bytes"), "image/png")},
        )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_update_avatar_invalid_format(ac):
    admin = make_admin()
    token = create_access_token(admin.email)

    with (
        patch("src.repository.users.get_user_by_email", return_value=admin),
        patch("src.services.redis_service.cache_get", return_value=None),
        patch("src.services.redis_service.cache_set", return_value=None),
    ):
        response = await ac.patch(
            "/api/users/me/avatar",
            headers=auth_headers(token),
            files={"file": ("doc.pdf", BytesIO(b"pdf_bytes"), "application/pdf")},
        )

    assert response.status_code == 400
