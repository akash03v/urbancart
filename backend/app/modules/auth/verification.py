from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.errors import error_body
from app.core.config import get_settings
from app.core.email import EmailDeliveryError, EmailNotConfiguredError, send_email
from app.core.security import generate_otp_code, hash_otp, otp_matches
from app.modules.auth.models import EmailOtp
from app.modules.users.models import User


def _error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=error_body(code, message))


def require_email_delivery() -> None:
    settings = get_settings()
    if not settings.email_delivery_configured:
        # Tests inject a memory sender, so this check is skipped when an override exists.
        from app.core.email import get_email_sender, MemoryEmailSender

        if not isinstance(get_email_sender(), MemoryEmailSender):
            raise _error(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "EMAIL_DELIVERY_NOT_CONFIGURED",
                "Email delivery is not configured. Set RESEND_API_KEY and RESEND_FROM_EMAIL.",
            )


def _latest_otp(db: Session, user: User) -> EmailOtp | None:
    return db.scalar(
        select(EmailOtp)
        .where(EmailOtp.user_id == user.id)
        .order_by(EmailOtp.created_at.desc())
    )


def issue_email_otp(db: Session, user: User, *, enforce_cooldown: bool = False) -> None:
    require_email_delivery()
    settings = get_settings()
    now = datetime.now(UTC)
    latest = _latest_otp(db, user)

    if enforce_cooldown and latest and latest.consumed_at is None:
        elapsed = (now - latest.created_at).total_seconds()
        if elapsed < settings.email_otp_resend_cooldown_seconds:
            raise _error(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "OTP_RESEND_COOLDOWN",
                "Please wait before requesting another verification code.",
            )

    if latest and latest.consumed_at is None:
        latest.consumed_at = now
        db.add(latest)

    otp = generate_otp_code()
    db.add(
        EmailOtp(
            user_id=user.id,
            otp_hash=hash_otp(otp),
            expires_at=now + timedelta(minutes=settings.email_otp_minutes),
        )
    )
    db.commit()

    try:
        send_email(
            to=user.email,
            subject="Your UrbanCart verification code",
            text=(
                f"Your UrbanCart verification code is {otp}. "
                f"It expires in {settings.email_otp_minutes} minutes."
            ),
            html=(
                f"<p>Your UrbanCart verification code is <strong>{otp}</strong>.</p>"
                f"<p>It expires in {settings.email_otp_minutes} minutes.</p>"
            ),
        )
    except EmailNotConfiguredError as exc:
        raise _error(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "EMAIL_DELIVERY_NOT_CONFIGURED",
            str(exc),
        ) from exc
    except EmailDeliveryError as exc:
        raise _error(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "EMAIL_DELIVERY_FAILED",
            "Unable to send the verification email.",
        ) from exc


def verify_email_otp(db: Session, user: User, code: str) -> User:
    settings = get_settings()
    now = datetime.now(UTC)
    otp_row = db.scalar(
        select(EmailOtp)
        .where(EmailOtp.user_id == user.id, EmailOtp.consumed_at.is_(None))
        .order_by(EmailOtp.created_at.desc())
    )

    if otp_row is None:
        raise _error(status.HTTP_400_BAD_REQUEST, "OTP_INVALID", "The verification code is invalid or expired.")

    if otp_row.expires_at <= now:
        otp_row.consumed_at = now
        db.add(otp_row)
        db.commit()
        raise _error(status.HTTP_400_BAD_REQUEST, "OTP_EXPIRED", "The verification code is invalid or expired.")

    if otp_row.attempts >= settings.email_otp_max_attempts:
        otp_row.consumed_at = now
        db.add(otp_row)
        db.commit()
        raise _error(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "OTP_ATTEMPTS_EXCEEDED",
            "Too many incorrect verification attempts. Request a new code.",
        )

    if not otp_matches(code.strip(), otp_row.otp_hash):
        otp_row.attempts += 1
        if otp_row.attempts >= settings.email_otp_max_attempts:
            otp_row.consumed_at = now
        db.add(otp_row)
        db.commit()
        raise _error(status.HTTP_400_BAD_REQUEST, "OTP_INVALID", "The verification code is invalid or expired.")

    otp_row.consumed_at = now
    user.email_verified = True
    db.add(otp_row)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
