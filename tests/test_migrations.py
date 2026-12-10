from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

ROOT = Path(__file__).resolve().parents[1]
APP_TABLES = {"members", "trainers", "halls", "workouts", "bookings"}


def _engine(tmp_path: Path) -> tuple[Engine, Config]:
    database_url = f"sqlite:///{tmp_path / 'club.sqlite3'}"
    engine = create_engine(database_url)

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["database_url"] = database_url
    return engine, config


def _insert_club(connection) -> dict[str, int]:
    member_id = connection.execute(
        text(
            "INSERT INTO members (full_name, email) "
            "VALUES ('Анна', 'anna@example.com') RETURNING id"
        )
    ).scalar_one()
    trainer_id = connection.execute(
        text(
            "INSERT INTO trainers (full_name, email, specialization) "
            "VALUES ('Игорь', 'igor@example.com', 'силовые') RETURNING id"
        )
    ).scalar_one()
    hall_id = connection.execute(
        text("INSERT INTO halls (name, capacity) VALUES ('Большой', 20) RETURNING id")
    ).scalar_one()
    workout_id = connection.execute(
        text(
            "INSERT INTO workouts "
            "(hall_id, trainer_id, title, starts_at, duration_minutes, capacity) "
            "VALUES (:hall_id, :trainer_id, 'Йога', '2026-06-01 10:00:00', 60, 10) "
            "RETURNING id"
        ),
        {"hall_id": hall_id, "trainer_id": trainer_id},
    ).scalar_one()
    connection.execute(
        text(
            "INSERT INTO bookings (workout_id, member_id) "
            "VALUES (:workout_id, :member_id)"
        ),
        {"workout_id": workout_id, "member_id": member_id},
    )
    return {
        "member_id": member_id,
        "trainer_id": trainer_id,
        "hall_id": hall_id,
        "workout_id": workout_id,
    }


def test_upgrade_downgrade_upgrade_and_database_rules(tmp_path: Path) -> None:
    engine, config = _engine(tmp_path)
    command.upgrade(config, "head")
    assert APP_TABLES <= set(inspect(engine).get_table_names())
    assert len(APP_TABLES) == 5
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA foreign_keys")).scalar_one() == 1

    with engine.begin() as connection:
        ids = _insert_club(connection)

    with pytest.raises(IntegrityError):
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO members (full_name, email) "
                    "VALUES ('Копия', 'anna@example.com')"
                )
            )

    with pytest.raises(IntegrityError):
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO workouts "
                    "(hall_id, title, starts_at, duration_minutes, capacity) "
                    "VALUES (999, 'Пустой зал', '2026-06-01 10:00:00', 30, 5)"
                )
            )

    with pytest.raises(IntegrityError):
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO workouts "
                    "(hall_id, title, starts_at, duration_minutes, capacity, status) "
                    "VALUES (:hall_id, 'Странное', '2026-06-01 10:00:00', 30, 5, 'nope')"
                ),
                {"hall_id": ids["hall_id"]},
            )

    with engine.begin() as connection:
        connection.execute(
            text("DELETE FROM workouts WHERE id = :workout_id"),
            {"workout_id": ids["workout_id"]},
        )
        left = connection.execute(text("SELECT count(*) FROM bookings")).scalar_one()
        assert left == 0

    with engine.begin() as connection:
        workout_id = connection.execute(
            text(
                "INSERT INTO workouts "
                "(hall_id, trainer_id, title, starts_at, duration_minutes, capacity) "
                "VALUES (:hall_id, :trainer_id, 'Силовая', '2026-06-02 18:00:00', 45, 8) "
                "RETURNING id"
            ),
            {"hall_id": ids["hall_id"], "trainer_id": ids["trainer_id"]},
        ).scalar_one()
        connection.execute(
            text("DELETE FROM trainers WHERE id = :trainer_id"),
            {"trainer_id": ids["trainer_id"]},
        )
        trainer_id = connection.execute(
            text("SELECT trainer_id FROM workouts WHERE id = :workout_id"),
            {"workout_id": workout_id},
        ).scalar_one()
        assert trainer_id is None
        connection.execute(
            text(
                "INSERT INTO bookings (workout_id, member_id) "
                "VALUES (:workout_id, :member_id)"
            ),
            {"workout_id": workout_id, "member_id": ids["member_id"]},
        )

    with pytest.raises(IntegrityError):
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM members WHERE id = :member_id"),
                {"member_id": ids["member_id"]},
            )

    with pytest.raises(IntegrityError):
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM halls WHERE id = :hall_id"),
                {"hall_id": ids["hall_id"]},
            )

    command.downgrade(config, "base")
    assert APP_TABLES.isdisjoint(inspect(engine).get_table_names())
    command.upgrade(config, "head")
    command.upgrade(config, "head")
    assert APP_TABLES <= set(inspect(engine).get_table_names())
    with engine.connect() as connection:
        assert (
            connection.execute(text("SELECT count(*) FROM members")).scalar_one() == 0
        )
    engine.dispose()
