from fastapi import Depends, FastAPI, Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers import bookings, halls, members, trainers, workouts

app = FastAPI(
    title="Fitness Club API",
    version="1.0.0",
    description=(
        "Практическая работа по дисциплине «Интернет-технологии»: "
        "REST API фитнес-клуба. Клиенты, тренеры, залы, занятия и записи. "
        "Схема базы меняется только миграциями Alembic."
    ),
)

app.include_router(members.router, prefix="/v1/members", tags=["members"])
app.include_router(trainers.router, prefix="/v1/trainers", tags=["trainers"])
app.include_router(halls.router, prefix="/v1/halls", tags=["halls"])
app.include_router(workouts.router, prefix="/v1/workouts", tags=["workouts"])
app.include_router(bookings.router, prefix="/v1/bookings", tags=["bookings"])


@app.get(
    "/health",
    responses={503: {"description": "База данных недоступна"}},
)
def health(response: Response, db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        db.rollback()
        response.status_code = 503
        return {"status": "error", "database": "down"}
    return {"status": "ok", "database": "up"}
