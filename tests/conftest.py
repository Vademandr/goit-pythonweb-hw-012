"""Shared pytest fixtures for unit and integration tests."""

from datetime import date, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.models import Contact, User, UserRole
from src.main import app
from src.services.auth import create_access_token, hash_password


def make_user(
    id: int = 1,
    username: str = "testuser",
    email: str = "test@example.com",
    password: str = "secret123",
    role: UserRole = UserRole.USER,
    is_verified: bool = True,
    avatar: str | None = None,
) -> User:
    """Build an in-memory :class:`User` instance for testing."""
    user = User()
    user.id = id
    user.username = username
    user.email = email
    user.hashed_password = hash_password(password)
    user.role = role
    user.is_verified = is_verified
    user.avatar = avatar
    user.verification_token = None
    user.password_reset_token = None
    user.refresh_token = None
    user.created_at = datetime(2025, 1, 1)
    user.updated_at = datetime(2025, 1, 1)
    return user


def make_admin(**kwargs) -> User:
    """Build an admin-role :class:`User` instance for testing."""
    kwargs.setdefault("role", UserRole.ADMIN)
    kwargs.setdefault("username", "adminuser")
    kwargs.setdefault("email", "admin@example.com")
    return make_user(**kwargs)


def make_contact(
    id: int = 1,
    user_id: int = 1,
    first_name: str = "John",
    last_name: str = "Doe",
    email: str = "john@example.com",
    phone: str = "+1234567890",
    birthday: date | None = None,
) -> Contact:
    """Build an in-memory :class:`Contact` instance for testing."""
    contact = Contact()
    contact.id = id
    contact.user_id = user_id
    contact.first_name = first_name
    contact.last_name = last_name
    contact.email = email
    contact.phone = phone
    contact.birthday = birthday or date(1990, 5, 15)
    contact.additional_data = None
    contact.created_at = datetime(2025, 1, 1)
    contact.updated_at = datetime(2025, 1, 1)
    return contact


@pytest.fixture
def mock_db():
    """Return a mock async database session."""
    session = AsyncMock(spec=AsyncSession)
    return session


@pytest.fixture
def test_user() -> User:
    return make_user()


@pytest.fixture
def test_admin() -> User:
    return make_admin()


@pytest.fixture
def test_contact() -> Contact:
    return make_contact()


@pytest.fixture
def user_token(test_user: User) -> str:
    return create_access_token(test_user.email)


@pytest.fixture
def admin_token(test_admin: User) -> str:
    return create_access_token(test_admin.email)


@pytest.fixture
def client(test_user: User):
    """Sync test client with mocked auth and Redis."""
    with (
        patch("src.services.auth.get_user_by_email", return_value=test_user),
        patch("src.services.redis_service.cache_get", return_value=None),
        patch("src.services.redis_service.cache_set", return_value=None),
        patch("src.services.redis_service.cache_delete", return_value=None),
    ):
        with TestClient(app) as c:
            yield c


@pytest.fixture
async def async_client(test_user: User):
    """Async test client with mocked auth and Redis."""
    with (
        patch("src.services.auth.get_user_by_email", return_value=test_user),
        patch("src.services.redis_service.cache_get", return_value=None),
        patch("src.services.redis_service.cache_set", return_value=None),
        patch("src.services.redis_service.cache_delete", return_value=None),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            yield ac
