from collections.abc import Sequence

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.services import apply_changes, get_or_404, list_by_id, persist, remove

router = APIRouter()


def _reject_capacity_below_workouts(
    db: Session,
    hall_id: int,
    capacity: int,
) -> None:
    peak = db.scalar(
        select(func.max(models.Workout.capacity)).where(
            models.Workout.hall_id == hall_id
        )
    )
    if peak is not None and capacity < peak:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="В зале есть занятие с большей вместимостью",
        )


@router.get("", response_model=list[schemas.HallRead])
def list_halls(db: Session = Depends(get_db)) -> Sequence[models.Hall]:
    return list_by_id(db, models.Hall)


@router.get("/{hall_id}", response_model=schemas.HallRead)
def get_hall(hall_id: int, db: Session = Depends(get_db)) -> models.Hall:
    return get_or_404(db, models.Hall, hall_id, "Зал не найден")


@router.post(
    "",
    response_model=schemas.HallRead,
    status_code=status.HTTP_201_CREATED,
)
def create_hall(
    payload: schemas.HallCreate,
    db: Session = Depends(get_db),
) -> models.Hall:
    return persist(db, models.Hall(**payload.model_dump()))


@router.patch("/{hall_id}", response_model=schemas.HallRead)
def update_hall(
    hall_id: int,
    payload: schemas.HallUpdate,
    db: Session = Depends(get_db),
) -> models.Hall:
    hall = get_or_404(db, models.Hall, hall_id, "Зал не найден")
    changes = payload.model_dump(exclude_unset=True)
    if "capacity" in changes:
        _reject_capacity_below_workouts(db, hall.id, changes["capacity"])
    apply_changes(hall, payload)
    return persist(db, hall)


@router.delete("/{hall_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_hall(hall_id: int, db: Session = Depends(get_db)) -> None:
    hall = get_or_404(db, models.Hall, hall_id, "Зал не найден")
    remove(db, hall)
