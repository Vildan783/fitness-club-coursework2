from collections.abc import Sequence

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.services import apply_changes, get_or_404, list_by_id, persist, remove

router = APIRouter()


@router.get("", response_model=list[schemas.TrainerRead])
def list_trainers(db: Session = Depends(get_db)) -> Sequence[models.Trainer]:
    return list_by_id(db, models.Trainer)


@router.get("/{trainer_id}", response_model=schemas.TrainerRead)
def get_trainer(trainer_id: int, db: Session = Depends(get_db)) -> models.Trainer:
    return get_or_404(db, models.Trainer, trainer_id, "Тренер не найден")


@router.post(
    "",
    response_model=schemas.TrainerRead,
    status_code=status.HTTP_201_CREATED,
)
def create_trainer(
    payload: schemas.TrainerCreate,
    db: Session = Depends(get_db),
) -> models.Trainer:
    return persist(db, models.Trainer(**payload.model_dump()))


@router.patch("/{trainer_id}", response_model=schemas.TrainerRead)
def update_trainer(
    trainer_id: int,
    payload: schemas.TrainerUpdate,
    db: Session = Depends(get_db),
) -> models.Trainer:
    trainer = get_or_404(db, models.Trainer, trainer_id, "Тренер не найден")
    apply_changes(trainer, payload)
    return persist(db, trainer)


@router.delete("/{trainer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_trainer(trainer_id: int, db: Session = Depends(get_db)) -> None:
    trainer = get_or_404(db, models.Trainer, trainer_id, "Тренер не найден")
    remove(db, trainer)
