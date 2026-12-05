from collections.abc import Sequence

from fastapi import APIRouter, status

from app import models, schemas
from app.database import DatabaseSession
from app.routers.crud import CRUD

router = APIRouter()
records = CRUD(models.User)


@router.get("", response_model=list[schemas.UserRead])
def list_users(
    db: DatabaseSession,
) -> Sequence[models.User]:
    return records.list(db)


@router.get("/{user_id}", response_model=schemas.UserRead)
def get_user(user_id: int, db: DatabaseSession) -> models.User:
    return records.get(db, user_id)


@router.post("", response_model=schemas.UserRead, status_code=status.HTTP_201_CREATED)
def create_user(payload: schemas.UserCreate, db: DatabaseSession) -> models.User:
    return records.create(db, payload)


@router.patch("/{user_id}", response_model=schemas.UserRead)
def update_user(
    user_id: int,
    payload: schemas.UserUpdate,
    db: DatabaseSession,
) -> models.User:
    return records.update(db, user_id, payload)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, db: DatabaseSession) -> None:
    records.delete(db, user_id)
