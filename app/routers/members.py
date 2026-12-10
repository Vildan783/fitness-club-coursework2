from collections.abc import Sequence

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.services import apply_changes, get_or_404, list_by_id, persist, remove

router = APIRouter()


@router.get("", response_model=list[schemas.MemberRead])
def list_members(db: Session = Depends(get_db)) -> Sequence[models.Member]:
    return list_by_id(db, models.Member)


@router.get("/{member_id}", response_model=schemas.MemberRead)
def get_member(member_id: int, db: Session = Depends(get_db)) -> models.Member:
    return get_or_404(db, models.Member, member_id, "Клиент не найден")


@router.post(
    "",
    response_model=schemas.MemberRead,
    status_code=status.HTTP_201_CREATED,
)
def create_member(
    payload: schemas.MemberCreate,
    db: Session = Depends(get_db),
) -> models.Member:
    return persist(db, models.Member(**payload.model_dump()))


@router.patch("/{member_id}", response_model=schemas.MemberRead)
def update_member(
    member_id: int,
    payload: schemas.MemberUpdate,
    db: Session = Depends(get_db),
) -> models.Member:
    member = get_or_404(db, models.Member, member_id, "Клиент не найден")
    apply_changes(member, payload)
    return persist(db, member)


@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_member(member_id: int, db: Session = Depends(get_db)) -> None:
    member = get_or_404(db, models.Member, member_id, "Клиент не найден")
    remove(db, member)
