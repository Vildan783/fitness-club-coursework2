import logging

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import settings
from app.database import DatabaseSession
from app.routers import comments, labels, projects, tasks, users

logger = logging.getLogger("TaskFlow")
logger.setLevel(settings.log_level.upper())
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")
    )
    logger.addHandler(handler)
logger.propagate = False

app = FastAPI(title="TaskFlow API — Fitness Club")
for resource, router in (
    ("projects", projects.router),
    ("users", users.router),
    ("labels", labels.router),
    ("tasks", tasks.router),
    ("comments", comments.router),
):
    app.include_router(router, prefix=f"/v1/{resource}", tags=[resource])


@app.exception_handler(SQLAlchemyError)
async def database_error(_request: Request, exc: SQLAlchemyError) -> JSONResponse:
    logger.error("Database operation failed (%s)", type(exc).__name__)
    return JSONResponse(status_code=503, content={"detail": "Database unavailable"})


@app.get("/health", responses={503: {"description": "Database unavailable"}})
def health(db: DatabaseSession, response: Response) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.critical("Database health check failed (%s)", type(exc).__name__)
        response.status_code = 503
        return {"status": "error", "database": "down"}

    logger.info("Health check succeeded")
    logger.debug("Database responded to SELECT 1")
    return {"status": "ok", "database": "up"}
