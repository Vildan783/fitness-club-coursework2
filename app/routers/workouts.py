from collections.abc import Sequence

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.services import apply_changes, get_or_404, persist, remove

router = APIRouter()


def _booked_count(db: Session, workout_id: int) -> int:
    count = db.scalar(
        select(func.count())
        .select_from(models.Booking)
        .where(models.Booking.workout_id == workout_id)
    )
    return int(count or 0)


def _reject_if_over_hall(capacity: int, hall: models.Hall | None) -> None:
    if hall is not None and capacity > hall.capacity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Вместимость занятия больше вместимости зала",
        )


@router.get("", response_model=list[schemas.WorkoutRead])
def list_workouts(
    db: Session = Depends(get_db),
    hall_id: int | None = None,
    trainer_id: int | None = None,
    status: schemas.WorkoutStatus | None = None,
) -> Sequence[models.Workout]:
    statement = select(models.Workout)
    if hall_id is not None:
        statement = statement.where(models.Workout.hall_id == hall_id)
    if trainer_id is not None:
        statement = statement.where(models.Workout.trainer_id == trainer_id)
    if status is not None:
        statement = statement.where(models.Workout.status == status)
    return db.scalars(statement.order_by(models.Workout.id)).all()


@router.get("/{workout_id}", response_model=schemas.WorkoutRead)
def get_workout(workout_id: int, db: Session = Depends(get_db)) -> models.Workout:
    return get_or_404(db, models.Workout, workout_id, "Занятие не найдено")


@router.post(
    "",
    response_model=schemas.WorkoutRead,
    status_code=status.HTTP_201_CREATED,
)
def create_workout(
    payload: schemas.WorkoutCreate,
    db: Session = Depends(get_db),
) -> models.Workout:
    hall = db.get(models.Hall, payload.hall_id)
    _reject_if_over_hall(payload.capacity, hall)
    return persist(db, models.Workout(**payload.model_dump()))


@router.patch("/{workout_id}", response_model=schemas.WorkoutRead)
def update_workout(
    workout_id: int,
    payload: schemas.WorkoutUpdate,
    db: Session = Depends(get_db),
) -> models.Workout:
    workout = get_or_404(db, models.Workout, workout_id, "Занятие не найдено")
    changes = payload.model_dump(exclude_unset=True)
    hall_id = changes.get("hall_id", workout.hall_id)
    capacity = changes.get("capacity", workout.capacity)
    _reject_if_over_hall(capacity, db.get(models.Hall, hall_id))
    if "capacity" in changes and changes["capacity"] < _booked_count(db, workout.id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Вместимость меньше числа текущих записей",
        )
    apply_changes(workout, payload)
    return persist(db, workout)


@router.delete("/{workout_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workout(workout_id: int, db: Session = Depends(get_db)) -> None:
    workout = get_or_404(db, models.Workout, workout_id, "Занятие не найдено")
    remove(db, workout)
