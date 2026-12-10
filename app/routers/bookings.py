from collections.abc import Sequence

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.services import apply_changes, get_or_404, persist, remove

router = APIRouter()


def _reject_if_not_bookable(db: Session, workout: models.Workout) -> None:
    if workout.status != "scheduled":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Записаться можно только на запланированное занятие",
        )
    booked = db.scalar(
        select(func.count())
        .select_from(models.Booking)
        .where(models.Booking.workout_id == workout.id)
    )
    if int(booked or 0) >= workout.capacity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="На занятии нет свободных мест",
        )


@router.get("", response_model=list[schemas.BookingRead])
def list_bookings(
    db: Session = Depends(get_db),
    workout_id: int | None = None,
    member_id: int | None = None,
) -> Sequence[models.Booking]:
    statement = select(models.Booking)
    if workout_id is not None:
        statement = statement.where(models.Booking.workout_id == workout_id)
    if member_id is not None:
        statement = statement.where(models.Booking.member_id == member_id)
    return db.scalars(statement.order_by(models.Booking.id)).all()


@router.get("/{booking_id}", response_model=schemas.BookingRead)
def get_booking(booking_id: int, db: Session = Depends(get_db)) -> models.Booking:
    return get_or_404(db, models.Booking, booking_id, "Запись не найдена")


@router.post(
    "",
    response_model=schemas.BookingRead,
    status_code=status.HTTP_201_CREATED,
)
def create_booking(
    payload: schemas.BookingCreate,
    db: Session = Depends(get_db),
) -> models.Booking:
    workout = db.get(models.Workout, payload.workout_id)
    if workout is not None:
        _reject_if_not_bookable(db, workout)
    return persist(db, models.Booking(**payload.model_dump()))


@router.patch("/{booking_id}", response_model=schemas.BookingRead)
def update_booking(
    booking_id: int,
    payload: schemas.BookingUpdate,
    db: Session = Depends(get_db),
) -> models.Booking:
    booking = get_or_404(db, models.Booking, booking_id, "Запись не найдена")
    changes = payload.model_dump(exclude_unset=True)
    new_workout_id = changes.get("workout_id", booking.workout_id)
    if new_workout_id != booking.workout_id:
        workout = db.get(models.Workout, new_workout_id)
        if workout is not None:
            _reject_if_not_bookable(db, workout)
    apply_changes(booking, payload)
    return persist(db, booking)


@router.delete("/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_booking(booking_id: int, db: Session = Depends(get_db)) -> None:
    booking = get_or_404(db, models.Booking, booking_id, "Запись не найдена")
    remove(db, booking)
