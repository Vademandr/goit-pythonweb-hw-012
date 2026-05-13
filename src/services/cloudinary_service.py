import cloudinary
import cloudinary.uploader

from src.conf.config import settings

cloudinary.config(
    cloud_name=settings.CLOUDINARY_NAME,
    api_key=settings.CLOUDINARY_API_KEY,
    api_secret=settings.CLOUDINARY_API_SECRET,
    secure=True,
)


async def upload_avatar(file_bytes: bytes, public_id: str) -> str:
    """Upload *file_bytes* to Cloudinary and return the secure URL.

    The image is cropped and resized to 250×250 pixels.
    *public_id* is used as the Cloudinary asset identifier (without extension).
    """
    result = cloudinary.uploader.upload(
        file_bytes,
        public_id=f"contacts_app/avatars/{public_id}",
        overwrite=True,
        crop="fill",
        width=250,
        height=250,
    )
    return result["secure_url"]
