"""Saved delivery addresses: one each for Home, Office and Other."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .models import Address, User
from .security import current_customer

router = APIRouter(prefix="/api/addresses")


class AddressOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    address: str


def saved(db: Session, user: User) -> list[Address]:
    return list(db.scalars(select(Address).where(Address.user_id == user.id).order_by(Address.label)))


def remember(db: Session, user: User, label: str, address: str) -> None:
    entry = db.scalar(select(Address).where(Address.user_id == user.id, Address.label == label))
    if entry is None:
        db.add(Address(user_id=user.id, label=label, address=address))
    else:
        entry.address = address


@router.get("", response_model=list[AddressOut])
def list_addresses(user: User = Depends(current_customer), db: Session = Depends(get_db)):
    return saved(db, user)


@router.delete("/{address_id}", response_model=list[AddressOut])
def remove(address_id: int, user: User = Depends(current_customer), db: Session = Depends(get_db)):
    entry = db.get(Address, address_id)
    if entry is None or entry.user_id != user.id:
        raise HTTPException(404, "Address not found")
    db.delete(entry)
    db.commit()
    return saved(db, user)
