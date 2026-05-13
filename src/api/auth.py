import secrets

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from src.conf.config import settings
from src.database.db import get_db
from src.repository import users as repo
from src.schemas.users import (
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshTokenRequest,
    TokenResponse,
    UserCreate,
    UserResponse,
)
from src.services.auth import create_access_token, create_refresh_token, verify_password
from src.services.email import send_password_reset_email, send_verification_email

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    body: UserCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Register a new user and send a verification email.

    Raises 409 if email or username is already taken.
    """
    if await repo.get_user_by_email(db, body.email):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    if await repo.get_user_by_username(db, body.username):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already taken")

    verification_token = secrets.token_urlsafe(32)
    user = await repo.create_user(db, body, verification_token)

    verification_url = f"{settings.APP_BASE_URL}/api/auth/verify-email/{verification_token}"
    background_tasks.add_task(send_verification_email, user.email, user.username, verification_url)

    return user


@router.post("/login", response_model=TokenResponse)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    """Authenticate user and return JWT access + refresh token pair.

    Raises 401 if credentials are invalid.
    """
    user = await repo.get_user_by_email(db, form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    access_token = create_access_token(user.email)
    refresh_token = create_refresh_token(user.email)
    await repo.update_refresh_token(db, user, refresh_token)

    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.get("/verify-email/{token}")
async def verify_email(token: str, db: AsyncSession = Depends(get_db)):
    """Verify a user's email address using the one-time *token* from the email link.

    Raises 400 if the token is invalid or already used.
    """
    user = await repo.verify_user_email(db, token)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token",
        )
    return {"message": "Email verified successfully"}


@router.post("/refresh", response_model=TokenResponse)
async def refresh_tokens(
    body: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """Issue a new access/refresh token pair given a valid *refresh_token*.

    Raises 401 if the refresh token is invalid, expired, or does not match the stored value.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid refresh token",
    )
    try:
        payload = jwt.decode(body.refresh_token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str | None = payload.get("sub")
        scope: str | None = payload.get("scope")
        if email is None or scope != "refresh_token":
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = await repo.get_user_by_email(db, email)
    if user is None or user.refresh_token != body.refresh_token:
        raise credentials_exception

    new_access_token = create_access_token(email)
    new_refresh_token = create_refresh_token(email)
    await repo.update_refresh_token(db, user, new_refresh_token)

    return TokenResponse(access_token=new_access_token, refresh_token=new_refresh_token)


@router.post("/forgot-password", status_code=status.HTTP_200_OK)
async def forgot_password(
    body: PasswordResetRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Send a password-reset email if *email* belongs to a registered user.

    Always returns 200 to avoid leaking whether an email is registered.
    """
    user = await repo.get_user_by_email(db, body.email)
    if user is not None:
        reset_token = secrets.token_urlsafe(32)
        await repo.set_password_reset_token(db, user, reset_token)
        reset_url = f"{settings.APP_BASE_URL}/api/auth/reset-password/{reset_token}"
        background_tasks.add_task(
            send_password_reset_email, user.email, user.username, reset_url
        )
    return {"message": "If that email is registered you will receive a reset link"}


@router.post("/reset-password", status_code=status.HTTP_200_OK)
async def reset_password(
    body: PasswordResetConfirm,
    db: AsyncSession = Depends(get_db),
):
    """Reset user password using a valid *token* received by email.

    Raises 400 if the token is invalid or already used.
    """
    user = await repo.reset_password(db, body.token, body.new_password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token",
        )

    from src.services.redis_service import cache_delete
    await cache_delete(f"user:{user.email}")

    return {"message": "Password has been reset successfully"}
