from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator

from src.database.models import UserRole


class UserCreate(BaseModel):
    """Schema for new user registration."""

    username: str
    email: EmailStr
    password: str

    @field_validator("username")
    @classmethod
    def username_length(cls, v: str) -> str:
        """Validate that username is between 3 and 50 characters."""
        if not 3 <= len(v.strip()) <= 50:
            raise ValueError("must be between 3 and 50 characters")
        return v.strip()

    @field_validator("password")
    @classmethod
    def password_length(cls, v: str) -> str:
        """Validate that password is at least 6 characters."""
        if len(v) < 6:
            raise ValueError("must be at least 6 characters")
        return v


class UserResponse(BaseModel):
    """Schema returned for user read operations."""

    id: int
    username: str
    email: str
    avatar: str | None
    role: UserRole
    is_verified: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    """Schema for JWT token pair response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshTokenRequest(BaseModel):
    """Schema for token refresh request body."""

    refresh_token: str


class PasswordResetRequest(BaseModel):
    """Schema for requesting a password reset email."""

    email: EmailStr


class PasswordResetConfirm(BaseModel):
    """Schema for confirming a password reset with a new password."""

    token: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def password_length(cls, v: str) -> str:
        """Validate that new password is at least 6 characters."""
        if len(v) < 6:
            raise ValueError("must be at least 6 characters")
        return v
