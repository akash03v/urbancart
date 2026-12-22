from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.pagination import pagination_params
from app.core.database import get_db
from app.modules.auth.dependencies import require_admin
from app.modules.returns import service
from app.modules.returns.schemas import ReturnAdminUpdate, ReturnListResponse, ReturnRequestPublic
from app.modules.users.models import User

router = APIRouter(prefix="/admin", tags=["admin-returns"])


@router.get("/returns", response_model=ReturnListResponse)
def admin_returns(
    db: Session = Depends(get_db),
    pagination: tuple[int, int] = Depends(pagination_params),
    status: str | None = Query(default=None, max_length=20),
    _admin: User = Depends(require_admin),
) -> ReturnListResponse:
    page, page_size = pagination
    return service.list_admin_returns(db, page=page, page_size=page_size, status_filter=status)


@router.get("/returns/{request_id}", response_model=ReturnRequestPublic)
def admin_return_detail(
    request_id: UUID,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> ReturnRequestPublic:
    return service.get_admin_return(db, request_id)


@router.post("/returns/{request_id}", response_model=ReturnRequestPublic)
def admin_update_return(
    request_id: UUID,
    payload: ReturnAdminUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> ReturnRequestPublic:
    return service.update_admin_return(db, admin, request_id, payload)
