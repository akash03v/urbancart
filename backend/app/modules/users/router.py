from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.cookies import clear_auth_cookies
from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user, require_verified_email
from app.modules.users.models import User
from app.modules.users.schemas import PasswordChangeRequest, ProfileUpdateRequest, UserPublic, serialize_user
from app.modules.users.service import change_password, update_profile

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserPublic)
def get_profile(current_user: User = Depends(get_current_user)) -> UserPublic:
    return serialize_user(current_user)


@router.patch("/me", response_model=UserPublic)
def patch_profile(
    payload: ProfileUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> UserPublic:
    user = update_profile(db, current_user, payload)
    return serialize_user(user)


@router.post("/me/password", status_code=status.HTTP_204_NO_CONTENT)
def post_password_change(
    payload: PasswordChangeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> Response:
    change_password(db, current_user, payload)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_auth_cookies(response)
    return response
