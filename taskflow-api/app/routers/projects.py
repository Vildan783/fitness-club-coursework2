from collections.abc import Sequence

from fastapi import APIRouter, status

from app import models, schemas
from app.database import DatabaseSession
from app.routers.crud import CRUD

router = APIRouter()
records = CRUD(models.Project)


@router.get("", response_model=list[schemas.ProjectRead])
def list_projects(
    db: DatabaseSession,
) -> Sequence[models.Project]:
    return records.list(db)


@router.get("/{project_id}", response_model=schemas.ProjectRead)
def get_project(project_id: int, db: DatabaseSession) -> models.Project:
    return records.get(db, project_id)


@router.post(
    "", response_model=schemas.ProjectRead, status_code=status.HTTP_201_CREATED
)
def create_project(
    payload: schemas.ProjectCreate, db: DatabaseSession
) -> models.Project:
    return records.create(db, payload)


@router.patch("/{project_id}", response_model=schemas.ProjectRead)
def update_project(
    project_id: int,
    payload: schemas.ProjectUpdate,
    db: DatabaseSession,
) -> models.Project:
    return records.update(db, project_id, payload)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, db: DatabaseSession) -> None:
    records.delete(db, project_id)
