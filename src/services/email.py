from pathlib import Path

from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType

from src.conf.config import settings

mail_config = ConnectionConfig(
    MAIL_USERNAME=settings.MAIL_USERNAME,
    MAIL_PASSWORD=settings.MAIL_PASSWORD,
    MAIL_FROM=settings.MAIL_FROM,
    MAIL_PORT=settings.MAIL_PORT,
    MAIL_SERVER=settings.MAIL_SERVER,
    MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
    MAIL_STARTTLS=settings.MAIL_STARTTLS,
    MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
    USE_CREDENTIALS=settings.MAIL_USE_CREDENTIALS,
    VALIDATE_CERTS=False,
    TEMPLATE_FOLDER=Path(__file__).parent.parent.parent / "templates",
)

fast_mail = FastMail(mail_config)


async def send_verification_email(email: str, username: str, verification_url: str) -> None:
    """Send an account-verification email with the given *verification_url*."""
    message = MessageSchema(
        subject="Verify your email – Contacts App",
        recipients=[email],
        template_body={
            "username": username,
            "verification_url": verification_url,
        },
        subtype=MessageType.html,
    )
    await fast_mail.send_message(message, template_name="email_verification.html")


async def send_password_reset_email(email: str, username: str, reset_url: str) -> None:
    """Send a password-reset email containing *reset_url* to *email*."""
    message = MessageSchema(
        subject="Password Reset – Contacts App",
        recipients=[email],
        template_body={
            "username": username,
            "reset_url": reset_url,
        },
        subtype=MessageType.html,
    )
    await fast_mail.send_message(message, template_name="password_reset.html")
