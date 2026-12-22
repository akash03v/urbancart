from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.addresses.schemas import AddressListResponse, AddressPublic, AddressUpdate, AddressWrite
from app.modules.addresses import service
from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import User

router = APIRouter(prefix="/users/me/addresses", tags=["addresses"])


@router.get("", response_model=AddressListResponse)
def read_addresses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AddressListResponse:
    return service.list_addresses(db, current_user)


@router.post("", response_model=AddressPublic, status_code=status.HTTP_201_CREATED)
def create_address(
    payload: AddressWrite,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AddressPublic:
    return service.create_address(db, current_user, payload)


@router.patch("/{address_id}", response_model=AddressPublic)
def update_address(
    address_id: UUID,
    payload: AddressUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AddressPublic:
    return service.update_address(db, current_user, address_id, payload)


@router.post("/{address_id}/default", response_model=AddressPublic)
def mark_default(
    address_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AddressPublic:
    return service.set_default_address(db, current_user, address_id)


@router.delete("/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_address(
    address_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    service.delete_address(db, current_user, address_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
