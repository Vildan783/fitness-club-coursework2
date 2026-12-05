from collections.abc import Sequence

from fastapi import APIRouter, status

from app import models, schemas
from app.database import DatabaseSession
from app.routers.crud import CRUD

router = APIRouter()
records = CRUD(models.Task)


@router.get("", response_model=list[schemas.TaskRead])
def list_tasks(
    db: DatabaseSession,
    project_id: int | None = None,
    status: schemas.TaskStatus | None = None,
    assignee_id: int | None = None,
    label_id: int | None = None,
    priority: schemas.TaskPriority | None = None,
) -> Sequence[models.Task]:
    return records.list(
        db,
        project_id=project_id,
        status=status,
        assignee_id=assignee_id,
        label_id=label_id,
        priority=priority,
    )


@router.get("/{task_id}", response_model=schemas.TaskRead)
def get_task(task_id: int, db: DatabaseSession) -> models.Task:
    return records.get(db, task_id)


@router.post("", response_model=schemas.TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(payload: schemas.TaskCreate, db: DatabaseSession) -> models.Task:
    return records.create(db, payload)


@router.patch("/{task_id}", response_model=schemas.TaskRead)
def update_task(
    task_id: int,
    payload: schemas.TaskUpdate,
    db: DatabaseSession,
) -> models.Task:
    return records.update(db, task_id, payload)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: DatabaseSession) -> None:
    records.delete(db, task_id)
