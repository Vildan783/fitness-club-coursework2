from collections.abc import Sequence

from fastapi import APIRouter, status

from app import models, schemas
from app.database import DatabaseSession
from app.routers.crud import CRUD

router = APIRouter()
records = CRUD(models.Label)


@router.get("", response_model=list[schemas.LabelRead])
def list_labels(
    db: DatabaseSession,
) -> Sequence[models.Label]:
    return records.list(db)


@router.get("/{label_id}", response_model=schemas.LabelRead)
def get_label(label_id: int, db: DatabaseSession) -> models.Label:
    return records.get(db, label_id)


@router.post("", response_model=schemas.LabelRead, status_code=status.HTTP_201_CREATED)
def create_label(payload: schemas.LabelCreate, db: DatabaseSession) -> models.Label:
    return records.create(db, payload)


@router.patch("/{label_id}", response_model=schemas.LabelRead)
def update_label(
    label_id: int,
    payload: schemas.LabelUpdate,
    db: DatabaseSession,
) -> models.Label:
    return records.update(db, label_id, payload)


@router.delete("/{label_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_label(label_id: int, db: DatabaseSession) -> None:
    records.delete(db, label_id)
