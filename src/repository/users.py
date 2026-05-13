from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.models import User
from src.schemas.users import UserCreate
from src.services.auth import hash_password


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    """Fetch a user by *email*; return ``None`` if not found."""
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def get_user_by_username(db: AsyncSession, username: str) -> User | None:
    """Fetch a user by *username*; return ``None`` if not found."""
    result = await db.execute(select(User).where(User.username == username))
    return result.scalar_one_or_none()


async def create_user(db: AsyncSession, body: UserCreate, verification_token: str) -> User:
    """Create and persist a new :class:`User` from registration *body*.

    The plain-text password is hashed before storage.
    """
    user = User(
        username=body.username,
        email=body.email,
        hashed_password=hash_password(body.password),
        verification_token=verification_token,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def verify_user_email(db: AsyncSession, token: str) -> User | None:
    """Mark the user matching *token* as verified and clear the token.

    Returns the updated :class:`User` or ``None`` if the token was not found.
    """
    result = await db.execute(select(User).where(User.verification_token == token))
    user = result.scalar_one_or_none()
    if user is None:
        return None
    user.is_verified = True
    user.verification_token = None
    await db.commit()
    await db.refresh(user)
    return user


async def update_refresh_token(db: AsyncSession, user: User, refresh_token: str | None) -> None:
    """Persist a new *refresh_token* value for *user*."""
    user.refresh_token = refresh_token
    await db.commit()


async def update_avatar(db: AsyncSession, user: User, avatar_url: str) -> User:
    """Update *user*'s avatar URL and return the refreshed user object."""
    user.avatar = avatar_url
    await db.commit()
    await db.refresh(user)
    return user


async def set_password_reset_token(
    db: AsyncSession, user: User, token: str | None
) -> None:
    """Store or clear the password-reset *token* for *user*."""
    user.password_reset_token = token
    await db.commit()


async def reset_password(db: AsyncSession, token: str, new_password: str) -> User | None:
    """Find user by *token*, update password hash, clear token, return user.

    Returns ``None`` if no user has the given reset token.
    """
    result = await db.execute(
        select(User).where(User.password_reset_token == token)
    )
    user = result.scalar_one_or_none()
    if user is None:
        return None
    user.hashed_password = hash_password(new_password)
    user.password_reset_token = None
    await db.commit()
    await db.refresh(user)
    return user
