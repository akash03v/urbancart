from fastapi import APIRouter, Depends

from app.modules.auth.dependencies import require_admin
from app.modules.users.models import User
from app.modules.users.schemas import UserPublic, serialize_user

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/session", response_model=UserPublic)
def admin_session(current_admin: User = Depends(require_admin)) -> UserPublic:
    return serialize_user(current_admin)
