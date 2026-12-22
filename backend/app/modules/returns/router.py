from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.pagination import pagination_params
from app.core.database import get_db
from app.modules.auth.dependencies import require_verified_email
from app.modules.returns import service
from app.modules.returns.schemas import ReturnListResponse, ReturnRequestPublic, ReturnRequestWrite
from app.modules.users.models import User

router = APIRouter(tags=["returns"])


@router.post("/returns", response_model=ReturnRequestPublic, status_code=201)
def create_return_request(
    payload: ReturnRequestWrite,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> ReturnRequestPublic:
    return service.create_return(db, current_user, payload)


@router.get("/returns", response_model=ReturnListResponse)
def list_returns(
    db: Session = Depends(get_db),
    pagination: tuple[int, int] = Depends(pagination_params),
    current_user: User = Depends(require_verified_email),
) -> ReturnListResponse:
    page, page_size = pagination
    return service.list_customer_returns(db, current_user, page=page, page_size=page_size)


@router.get("/returns/{request_id}", response_model=ReturnRequestPublic)
def read_return(
    request_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> ReturnRequestPublic:
    return service.get_customer_return(db, current_user, request_id)
