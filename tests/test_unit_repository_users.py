"""Unit tests for src.repository.users."""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.models import User, UserRole
from src.repository import users as repo
from src.schemas.users import UserCreate
from tests.conftest import make_user


@pytest.mark.asyncio
async def test_get_user_by_email_found(mock_db):
    user = make_user()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = user
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await repo.get_user_by_email(mock_db, "test@example.com")

    assert result is user


@pytest.mark.asyncio
async def test_get_user_by_email_not_found(mock_db):
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await repo.get_user_by_email(mock_db, "nobody@example.com")

    assert result is None


@pytest.mark.asyncio
async def test_get_user_by_username_found(mock_db):
    user = make_user()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = user
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await repo.get_user_by_username(mock_db, "testuser")

    assert result is user


@pytest.mark.asyncio
async def test_get_user_by_username_not_found(mock_db):
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await repo.get_user_by_username(mock_db, "ghost")

    assert result is None


@pytest.mark.asyncio
async def test_create_user(mock_db):
    body = UserCreate(username="newuser", email="new@example.com", password="pass123")
    token = "verify_token_abc"

    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()

    with patch("src.repository.users.hash_password", return_value="hashed_pass"):
        user = await repo.create_user(mock_db, body, token)

    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once()
    assert user.username == "newuser"
    assert user.email == "new@example.com"
    assert user.verification_token == token
    assert user.hashed_password == "hashed_pass"


@pytest.mark.asyncio
async def test_verify_user_email_success(mock_db):
    user = make_user(is_verified=False)
    user.verification_token = "good_token"
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = user
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()

    result = await repo.verify_user_email(mock_db, "good_token")

    assert result is user
    assert user.is_verified is True
    assert user.verification_token is None


@pytest.mark.asyncio
async def test_verify_user_email_invalid_token(mock_db):
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await repo.verify_user_email(mock_db, "bad_token")

    assert result is None


@pytest.mark.asyncio
async def test_update_refresh_token(mock_db):
    user = make_user()
    mock_db.commit = AsyncMock()

    await repo.update_refresh_token(mock_db, user, "new_refresh_token")

    assert user.refresh_token == "new_refresh_token"
    mock_db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_update_avatar(mock_db):
    user = make_user()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()

    result = await repo.update_avatar(mock_db, user, "https://cdn.example.com/avatar.jpg")

    assert result is user
    assert user.avatar == "https://cdn.example.com/avatar.jpg"


@pytest.mark.asyncio
async def test_set_password_reset_token(mock_db):
    user = make_user()
    mock_db.commit = AsyncMock()

    await repo.set_password_reset_token(mock_db, user, "reset_abc")

    assert user.password_reset_token == "reset_abc"
    mock_db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_reset_password_success(mock_db):
    user = make_user()
    user.password_reset_token = "reset_token"
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = user
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()

    with patch("src.repository.users.hash_password", return_value="new_hashed"):
        result = await repo.reset_password(mock_db, "reset_token", "newpassword")

    assert result is user
    assert user.hashed_password == "new_hashed"
    assert user.password_reset_token is None


@pytest.mark.asyncio
async def test_reset_password_invalid_token(mock_db):
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await repo.reset_password(mock_db, "bad_token", "newpass")

    assert result is None
