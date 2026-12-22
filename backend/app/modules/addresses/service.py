from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.errors import error_body
from app.modules.addresses.models import Address
from app.modules.addresses.schemas import AddressListResponse, AddressPublic, AddressUpdate, AddressWrite
from app.modules.users.models import User


def _http_error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=error_body(code, message))


def serialize_address(address: Address) -> AddressPublic:
    return AddressPublic(
        id=address.id,
        label=address.label,
        recipient_name=address.recipient_name,
        phone=address.phone,
        line1=address.line1,
        line2=address.line2,
        landmark=address.landmark,
        city=address.city,
        state=address.state,
        postal_code=address.postal_code,
        country=address.country,
        is_default=address.is_default,
        created_at=address.created_at,
        updated_at=address.updated_at,
    )


def _owned_address(db: Session, user: User, address_id: UUID) -> Address:
    address = db.scalar(select(Address).where(Address.id == address_id, Address.user_id == user.id))
    if address is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Address not found.")
    return address


def _clear_default(db: Session, user_id) -> None:
    current = db.scalars(select(Address).where(Address.user_id == user_id, Address.is_default.is_(True))).all()
    for address in current:
        address.is_default = False
    db.flush()


def list_addresses(db: Session, user: User) -> AddressListResponse:
    items = db.scalars(
        select(Address).where(Address.user_id == user.id).order_by(Address.is_default.desc(), Address.created_at.desc())
    ).all()
    return AddressListResponse(items=[serialize_address(item) for item in items])


def get_owned_address(db: Session, user: User, address_id: UUID) -> Address:
    return _owned_address(db, user, address_id)


def create_address(db: Session, user: User, payload: AddressWrite) -> AddressPublic:
    existing_count = len(db.scalars(select(Address.id).where(Address.user_id == user.id)).all())
    make_default = payload.is_default or existing_count == 0
    if make_default:
        _clear_default(db, user.id)
    address = Address(
        user_id=user.id,
        label=payload.label,
        recipient_name=payload.recipient_name,
        phone=payload.phone,
        line1=payload.line1,
        line2=payload.line2,
        landmark=payload.landmark,
        city=payload.city,
        state=payload.state,
        postal_code=payload.postal_code,
        country=payload.country,
        is_default=make_default,
    )
    db.add(address)
    db.commit()
    db.refresh(address)
    return serialize_address(address)


def update_address(db: Session, user: User, address_id: UUID, payload: AddressUpdate) -> AddressPublic:
    address = _owned_address(db, user, address_id)
    data = payload.model_dump(exclude_unset=True)
    if data.get("is_default") is True:
        _clear_default(db, user.id)
        address.is_default = True
    elif data.get("is_default") is False and address.is_default:
        raise _http_error(
            status.HTTP_400_BAD_REQUEST,
            "DEFAULT_ADDRESS_REQUIRED",
            "Choose another default address before removing this default.",
        )
    data.pop("is_default", None)
    for field, value in data.items():
        setattr(address, field, value)
    db.commit()
    db.refresh(address)
    return serialize_address(address)


def set_default_address(db: Session, user: User, address_id: UUID) -> AddressPublic:
    address = _owned_address(db, user, address_id)
    _clear_default(db, user.id)
    address.is_default = True
    db.commit()
    db.refresh(address)
    return serialize_address(address)


def delete_address(db: Session, user: User, address_id: UUID) -> None:
    address = _owned_address(db, user, address_id)
    was_default = address.is_default
    db.delete(address)
    db.flush()
    if was_default:
        replacement = db.scalar(
            select(Address).where(Address.user_id == user.id).order_by(Address.created_at.desc())
        )
        if replacement is not None:
            replacement.is_default = True
    db.commit()
