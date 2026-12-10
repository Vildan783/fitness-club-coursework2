import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import app

ROOT = Path(__file__).resolve().parents[1]


def enable_sqlite_foreign_keys(engine: Engine) -> None:
    """SQLite по умолчанию не проверяет внешние ключи и сам открывает транзакцию.

    Отдельный BEGIN нужен, чтобы savepoint в тестах откатывал записи,
    а не фиксировал их в файле. На PostgreSQL эти слушатели не вешаются.
    """
    if engine.dialect.name != "sqlite":
        return

    @event.listens_for(engine, "connect")
    def _prepare(dbapi_connection, _record) -> None:
        dbapi_connection.isolation_level = None
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    @event.listens_for(engine, "begin")
    def _begin(connection) -> None:
        connection.exec_driver_sql("BEGIN")


@pytest.fixture(scope="session")
def db_engine(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Engine]:
    sqlite_file = tmp_path_factory.mktemp("db") / "fitness.sqlite3"
    database_url = os.environ.get("TEST_DATABASE_URL", f"sqlite:///{sqlite_file}")
    engine = create_engine(database_url)
    enable_sqlite_foreign_keys(engine)

    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["database_url"] = database_url
    command.upgrade(config, "head")
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def client(db_engine: Engine) -> Iterator[TestClient]:
    connection = db_engine.connect()
    transaction = connection.begin()

    def override_db() -> Iterator[Session]:
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
        transaction.rollback()
        connection.close()
