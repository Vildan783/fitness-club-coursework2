from collections.abc import Sequence

from fastapi import APIRouter, status

from app import models, schemas
from app.database import DatabaseSession
from app.routers.crud import CRUD

router = APIRouter()
records = CRUD(models.Comment)


@router.get("", response_model=list[schemas.CommentRead])
def list_comments(
    db: DatabaseSession,
    task_id: int | None = None,
    author_id: int | None = None,
) -> Sequence[models.Comment]:
    return records.list(db, task_id=task_id, author_id=author_id)


@router.get("/{comment_id}", response_model=schemas.CommentRead)
def get_comment(comment_id: int, db: DatabaseSession) -> models.Comment:
    return records.get(db, comment_id)


@router.post(
    "", response_model=schemas.CommentRead, status_code=status.HTTP_201_CREATED
)
def create_comment(
    payload: schemas.CommentCreate, db: DatabaseSession
) -> models.Comment:
    return records.create(db, payload)


@router.patch("/{comment_id}", response_model=schemas.CommentRead)
def update_comment(
    comment_id: int,
    payload: schemas.CommentUpdate,
    db: DatabaseSession,
) -> models.Comment:
    return records.update(db, comment_id, payload)


@router.delete("/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(comment_id: int, db: DatabaseSession) -> None:
    records.delete(db, comment_id)
