from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.errors import error_body
from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    generate_csrf_token,
    generate_refresh_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.modules.auth.models import RefreshToken
from app.modules.auth.schemas import LoginRequest, RegisterRequest
from app.modules.auth.verification import issue_email_otp, require_email_delivery
from app.modules.users.models import User


def _auth_error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=error_body(code, message))


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def issue_session(db: Session, user: User) -> tuple[str, str, str, int]:
    settings = get_settings()
    access_token, expires_in = create_access_token(user_id=user.id, role=user.role)
    refresh_token = generate_refresh_token()
    csrf_token = generate_csrf_token()

    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(refresh_token),
            expires_at=datetime.now(UTC) + timedelta(days=settings.jwt_refresh_token_days),
        )
    )
    db.commit()
    return access_token, refresh_token, csrf_token, expires_in


def register_customer(db: Session, payload: RegisterRequest) -> User:
    if get_user_by_email(db, payload.email):
        raise _auth_error(status.HTTP_409_CONFLICT, "EMAIL_ALREADY_REGISTERED", "An account with this email already exists.")

    require_email_delivery()

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        role="customer",
        is_active=True,
        email_verified=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    try:
        issue_email_otp(db, user)
    except HTTPException:
        db.delete(user)
        db.commit()
        raise
    return user


def authenticate_user(db: Session, payload: LoginRequest) -> User:
    user = get_user_by_email(db, payload.email)
    if user is None or not user.password_hash or not verify_password(payload.password, user.password_hash):
        raise _auth_error(status.HTTP_401_UNAUTHORIZED, "INVALID_CREDENTIALS", "Invalid email or password.")
    if not user.is_active:
        raise _auth_error(status.HTTP_403_FORBIDDEN, "ACCOUNT_DISABLED", "This account is disabled.")
    return user


def rotate_refresh_token(db: Session, raw_refresh_token: str) -> tuple[User, str, str, str, int]:
    token_row = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_refresh_token)))
    now = datetime.now(UTC)

    if (
        token_row is None
        or token_row.revoked_at is not None
        or token_row.expires_at <= now
    ):
        raise _auth_error(status.HTTP_401_UNAUTHORIZED, "INVALID_REFRESH_TOKEN", "Refresh token is invalid or expired.")

    user = db.get(User, token_row.user_id)
    if user is None or not user.is_active:
        raise _auth_error(status.HTTP_401_UNAUTHORIZED, "INVALID_REFRESH_TOKEN", "Refresh token is invalid or expired.")

    token_row.revoked_at = now
    db.add(token_row)
    db.commit()
    access_token, refresh_token, csrf_token, expires_in = issue_session(db, user)
    return user, access_token, refresh_token, csrf_token, expires_in


def revoke_refresh_token(db: Session, raw_refresh_token: str | None) -> None:
    if not raw_refresh_token:
        return
    token_row = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_refresh_token)))
    if token_row and token_row.revoked_at is None:
        token_row.revoked_at = datetime.now(UTC)
        db.add(token_row)
        db.commit()


def revoke_all_refresh_tokens(db: Session, user: User) -> None:
    now = datetime.now(UTC)
    tokens = db.scalars(
        select(RefreshToken).where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
    ).all()
    for token in tokens:
        token.revoked_at = now
        db.add(token)
    db.commit()


def admin_account_exists(db: Session) -> bool:
    return db.scalar(select(User.id).where(User.role == "admin")) is not None


def create_admin_user(db: Session, *, email: str, password: str, full_name: str) -> User:
    if admin_account_exists(db):
        raise ValueError("An admin account already exists.")

    normalized_email = email.strip().lower()
    existing = get_user_by_email(db, normalized_email)
    if existing:
        raise ValueError("An account with this email already exists.")

    user = User(
        email=normalized_email,
        password_hash=hash_password(password),
        full_name=full_name.strip(),
        role="admin",
        is_active=True,
        email_verified=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
