from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.db import get_db
from src.database.models import User, UserRole
from src.repository import users as repo
from src.schemas.users import UserResponse
from src.services.auth import get_current_user, require_role
from src.services.cloudinary_service import upload_avatar
from src.services.limiter import limiter

router = APIRouter(prefix="/api/users", tags=["users"])

_ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}


@router.get("/me", response_model=UserResponse)
@limiter.limit("5/minute")
async def get_me(request: Request, current_user: User = Depends(get_current_user)):
    """Return the profile of the currently authenticated user."""
    return current_user


@router.patch("/me/avatar", response_model=UserResponse)
async def update_avatar_endpoint(
    file: UploadFile = File(...),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Upload a new avatar image for the current user (admin only).

    Accepts JPEG, PNG, GIF, or WebP images.
    Raises 400 for unsupported formats, 403 if the caller is not an admin.
    """
    if file.content_type not in _ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image format. Allowed: jpeg, png, gif, webp",
        )
    file_bytes = await file.read()
    avatar_url = await upload_avatar(file_bytes, f"user_{current_user.id}")

    from src.services.redis_service import cache_delete
    await cache_delete(f"user:{current_user.email}")

    return await repo.update_avatar(db, current_user, avatar_url)
