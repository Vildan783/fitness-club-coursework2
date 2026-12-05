import logging
from collections.abc import Sequence

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import Base

logger = logging.getLogger("TaskFlow.CRUD")


class CRUD[Model: Base]:
    def __init__(self, model: type[Model]) -> None:
        self.model = model
        self.resource = model.__name__

    def list(self, db: Session, **filters: int | str | None) -> Sequence[Model]:
        active_filters = {
            key: value for key, value in filters.items() if value is not None
        }
        statement = (
            select(self.model).filter_by(**active_filters).order_by(self.model.id)
        )
        logger.debug("Listing %s records", self.resource)
        return db.scalars(statement).all()

    def get(self, db: Session, record_id: int) -> Model:
        logger.debug("Fetching %s id=%s", self.resource, record_id)
        record = db.get(self.model, record_id)
        if record is None:
            logger.warning("%s id=%s not found", self.resource, record_id)
            raise HTTPException(status_code=404, detail=f"{self.resource} not found")
        return record

    def create(self, db: Session, payload: BaseModel) -> Model:
        record = self.model(**payload.model_dump())
        db.add(record)
        self.commit(db)
        logger.info("Created %s id=%s", self.resource, record.id)
        return record

    def update(self, db: Session, record_id: int, payload: BaseModel) -> Model:
        record = self.get(db, record_id)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(record, field, value)
        self.commit(db)
        logger.info("Updated %s id=%s", self.resource, record_id)
        return record

    def delete(self, db: Session, record_id: int) -> None:
        db.delete(self.get(db, record_id))
        self.commit(db)
        logger.info("Deleted %s id=%s", self.resource, record_id)

    def commit(self, db: Session) -> None:
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            logger.warning("Integrity conflict while writing %s", self.resource)
            raise HTTPException(
                status_code=409, detail="Data integrity conflict"
            ) from exc
        except SQLAlchemyError:
            db.rollback()
            raise
