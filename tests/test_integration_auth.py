"""Integration tests for /api/auth routes."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.database.models import User, UserRole
from src.main import app
from src.services.auth import create_access_token, create_refresh_token, hash_password
from tests.conftest import make_user


@pytest.fixture
async def ac():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client


@pytest.mark.asyncio
async def test_register_success(ac):
    new_user = make_user(username="newuser", email="new@example.com")
    with (
        patch("src.api.auth.repo.get_user_by_email", return_value=None),
        patch("src.api.auth.repo.get_user_by_username", return_value=None),
        patch("src.api.auth.repo.create_user", return_value=new_user),
        patch("src.api.auth.send_verification_email", new_callable=AsyncMock),
    ):
        response = await ac.post(
            "/api/auth/register",
            json={"username": "newuser", "email": "new@example.com", "password": "pass123"},
        )

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "new@example.com"


@pytest.mark.asyncio
async def test_register_duplicate_email(ac):
    existing = make_user()
    with patch("src.api.auth.repo.get_user_by_email", return_value=existing):
        response = await ac.post(
            "/api/auth/register",
            json={"username": "other", "email": "test@example.com", "password": "pass123"},
        )

    assert response.status_code == 409
    assert "Email already registered" in response.json()["detail"]


@pytest.mark.asyncio
async def test_register_duplicate_username(ac):
    existing = make_user()
    with (
        patch("src.api.auth.repo.get_user_by_email", return_value=None),
        patch("src.api.auth.repo.get_user_by_username", return_value=existing),
    ):
        response = await ac.post(
            "/api/auth/register",
            json={"username": "testuser", "email": "other@example.com", "password": "pass123"},
        )

    assert response.status_code == 409
    assert "Username already taken" in response.json()["detail"]


@pytest.mark.asyncio
async def test_login_success(ac):
    user = make_user(password="secret123")
    with (
        patch("src.api.auth.repo.get_user_by_email", return_value=user),
        patch("src.api.auth.repo.update_refresh_token", new_callable=AsyncMock),
    ):
        response = await ac.post(
            "/api/auth/login",
            data={"username": "test@example.com", "password": "secret123"},
        )

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_invalid_credentials(ac):
    with patch("src.api.auth.repo.get_user_by_email", return_value=None):
        response = await ac.post(
            "/api/auth/login",
            data={"username": "wrong@example.com", "password": "wrong"},
        )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_wrong_password(ac):
    user = make_user(password="correctpass")
    with patch("src.api.auth.repo.get_user_by_email", return_value=user):
        response = await ac.post(
            "/api/auth/login",
            data={"username": "test@example.com", "password": "wrongpass"},
        )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_verify_email_success(ac):
    user = make_user(is_verified=True)
    with patch("src.api.auth.repo.verify_user_email", return_value=user):
        response = await ac.get("/api/auth/verify-email/valid_token")

    assert response.status_code == 200
    assert response.json()["message"] == "Email verified successfully"


@pytest.mark.asyncio
async def test_verify_email_invalid_token(ac):
    with patch("src.api.auth.repo.verify_user_email", return_value=None):
        response = await ac.get("/api/auth/verify-email/bad_token")

    assert response.status_code == 400


@pytest.mark.asyncio
async def test_refresh_tokens_success(ac):
    user = make_user()
    refresh_token = create_refresh_token(user.email)
    user.refresh_token = refresh_token

    with (
        patch("src.api.auth.repo.get_user_by_email", return_value=user),
        patch("src.api.auth.repo.update_refresh_token", new_callable=AsyncMock),
    ):
        response = await ac.post(
            "/api/auth/refresh", json={"refresh_token": refresh_token}
        )

    assert response.status_code == 200
    assert "access_token" in response.json()


@pytest.mark.asyncio
async def test_refresh_tokens_invalid(ac):
    response = await ac.post(
        "/api/auth/refresh", json={"refresh_token": "not.a.valid.token"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_forgot_password_existing_email(ac):
    user = make_user()
    with (
        patch("src.api.auth.repo.get_user_by_email", return_value=user),
        patch("src.api.auth.repo.set_password_reset_token", new_callable=AsyncMock),
        patch("src.api.auth.send_password_reset_email", new_callable=AsyncMock),
    ):
        response = await ac.post(
            "/api/auth/forgot-password", json={"email": "test@example.com"}
        )

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_forgot_password_unknown_email(ac):
    with patch("src.api.auth.repo.get_user_by_email", return_value=None):
        response = await ac.post(
            "/api/auth/forgot-password", json={"email": "unknown@example.com"}
        )

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_reset_password_success(ac):
    user = make_user()
    with (
        patch("src.api.auth.repo.reset_password", return_value=user),
        patch("src.services.redis_service.cache_delete", new_callable=AsyncMock),
    ):
        response = await ac.post(
            "/api/auth/reset-password",
            json={"token": "valid_token", "new_password": "newpass123"},
        )

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_reset_password_invalid_token(ac):
    with patch("src.api.auth.repo.reset_password", return_value=None):
        response = await ac.post(
            "/api/auth/reset-password",
            json={"token": "bad_token", "new_password": "newpass123"},
        )

    assert response.status_code == 400
