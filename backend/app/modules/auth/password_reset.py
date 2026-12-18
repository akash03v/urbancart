from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.errors import error_body
from app.core.config import get_settings
from app.core.email import EmailDeliveryError, send_email
from app.core.security import generate_url_token, hash_password, hash_token
from app.modules.auth.models import PasswordResetToken
from app.modules.auth.service import get_user_by_email, revoke_all_refresh_tokens
from app.modules.auth.verification import require_email_delivery
from app.modules.users.models import User

GENERIC_RESET_MESSAGE = "If an account exists for that email, a password reset link has been sent."


def _error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=error_body(code, message))


def request_password_reset(db: Session, email: str) -> str:
    require_email_delivery()
    settings = get_settings()
    user = get_user_by_email(db, email)
    if user is None or not user.is_active:
        return GENERIC_RESET_MESSAGE

    now = datetime.now(UTC)
    existing = db.scalars(
        select(PasswordResetToken).where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.consumed_at.is_(None),
        )
    ).all()
    for token_row in existing:
        token_row.consumed_at = now
        db.add(token_row)

    raw_token = generate_url_token()
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=now + timedelta(minutes=settings.password_reset_minutes),
        )
    )
    db.commit()

    reset_url = f"{settings.frontend_url.rstrip('/')}/reset-password?token={raw_token}"
    try:
        send_email(
            to=user.email,
            subject="Reset your UrbanCart password",
            text=(
                "Use this link to reset your UrbanCart password. "
                f"It expires in {settings.password_reset_minutes} minutes.\n\n{reset_url}"
            ),
            html=(
                "<p>Use this link to reset your UrbanCart password. "
                f"It expires in {settings.password_reset_minutes} minutes.</p>"
                f'<p><a href="{reset_url}">Reset password</a></p>'
            ),
        )
    except EmailDeliveryError:
        # Keep the public response generic so delivery problems cannot be used to probe emails.
        return GENERIC_RESET_MESSAGE

    return GENERIC_RESET_MESSAGE


def reset_password(db: Session, raw_token: str, new_password: str) -> None:
    now = datetime.now(UTC)
    token_row = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_token(raw_token)))
    if (
        token_row is None
        or token_row.consumed_at is not None
        or token_row.expires_at <= now
    ):
        raise _error(status.HTTP_400_BAD_REQUEST, "INVALID_RESET_TOKEN", "This password reset link is invalid or expired.")

    user = db.get(User, token_row.user_id)
    if user is None or not user.is_active:
        raise _error(status.HTTP_400_BAD_REQUEST, "INVALID_RESET_TOKEN", "This password reset link is invalid or expired.")

    user.password_hash = hash_password(new_password)
    token_row.consumed_at = now
    db.add(user)
    db.add(token_row)
    db.commit()
    revoke_all_refresh_tokens(db, user)
