from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.common.errors import error_body
from app.core.security import hash_password, verify_password
from app.modules.auth.service import revoke_all_refresh_tokens
from app.modules.users.models import User
from app.modules.users.schemas import PasswordChangeRequest, ProfileUpdateRequest


def update_profile(db: Session, user: User, payload: ProfileUpdateRequest) -> User:
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.phone is not None or "phone" in payload.model_fields_set:
        user.phone = payload.phone
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def change_password(db: Session, user: User, payload: PasswordChangeRequest) -> None:
    if not user.password_hash:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_body("PASSWORD_NOT_SET", "This account does not have a password yet. Use password reset to set one."),
        )
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error_body("INVALID_CREDENTIALS", "Current password is incorrect."),
        )
    user.password_hash = hash_password(payload.new_password)
    db.add(user)
    db.commit()
    revoke_all_refresh_tokens(db, user)
