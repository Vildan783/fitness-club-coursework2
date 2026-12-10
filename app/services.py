from collections.abc import Sequence
from typing import TypeVar

from fastapi import HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import Base

ModelT = TypeVar("ModelT", bound=Base)

INTEGRITY_DETAIL = "Нарушено ограничение целостности данных"


def get_or_404(db: Session, model: type[ModelT], record_id: int, detail: str) -> ModelT:
    record = db.get(model, record_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
    return record


def apply_changes(instance: object, payload: BaseModel) -> None:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(instance, field, value)


def persist(db: Session, instance: ModelT) -> ModelT:
    db.add(instance)
    commit_or_conflict(db)
    db.refresh(instance)
    return instance


def remove(db: Session, instance: object) -> None:
    db.delete(instance)
    commit_or_conflict(db)


def commit_or_conflict(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=INTEGRITY_DETAIL,
        ) from exc


def list_by_id(db: Session, model: type[ModelT]) -> Sequence[ModelT]:
    id_column = model.__table__.c.id
    return db.scalars(select(model).order_by(id_column)).all()
