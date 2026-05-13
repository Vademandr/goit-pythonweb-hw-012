from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession

from src.conf.config import settings
from src.database.db import get_db
from src.database.models import User, UserRole

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Return ``True`` if *plain_password* matches the bcrypt *hashed_password*."""
    return pwd_context.verify(plain_password, hashed_password)


def hash_password(password: str) -> str:
    """Return bcrypt hash of *password*."""
    return pwd_context.hash(password)


def _create_token(data: dict[str, Any], expires_delta: timedelta) -> str:
    """Encode a JWT token with *data* payload that expires after *expires_delta*."""
    payload = data.copy()
    payload["exp"] = datetime.now(timezone.utc) + expires_delta
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_access_token(user_email: str) -> str:
    """Create a short-lived JWT access token for *user_email*."""
    return _create_token(
        {"sub": user_email, "scope": "access_token"},
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_refresh_token(user_email: str) -> str:
    """Create a long-lived JWT refresh token for *user_email*."""
    return _create_token(
        {"sub": user_email, "scope": "refresh_token"},
        timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Validate JWT access token and return the corresponding :class:`User`.

    Tries to load the user from Redis cache first; falls back to the database
    and populates the cache on a cache miss.

    Raises :class:`fastapi.HTTPException` 401 if the token is invalid.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str | None = payload.get("sub")
        scope: str | None = payload.get("scope")
        if email is None or scope != "access_token":
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    from src.services.redis_service import USER_CACHE_TTL, cache_get, cache_set

    cache_key = f"user:{email}"
    cached = await cache_get(cache_key)
    if cached is not None:
        user = User(**cached)
        return user

    from src.repository.users import get_user_by_email

    user = await get_user_by_email(db, email)
    if user is None:
        raise credentials_exception

    user_data = {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "hashed_password": user.hashed_password,
        "avatar": user.avatar,
        "role": user.role.value if isinstance(user.role, UserRole) else user.role,
        "is_verified": user.is_verified,
        "verification_token": user.verification_token,
        "password_reset_token": user.password_reset_token,
        "refresh_token": user.refresh_token,
        "created_at": user.created_at.isoformat(),
        "updated_at": user.updated_at.isoformat(),
    }
    await cache_set(cache_key, user_data, ttl=USER_CACHE_TTL)
    return user


def require_role(*roles: UserRole):
    """Return a FastAPI dependency that enforces the caller has one of *roles*.

    Usage::

        @router.delete("/admin-only")
        async def admin_endpoint(user: User = Depends(require_role(UserRole.ADMIN))):
            ...
    """

    async def _check(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user

    return _check
