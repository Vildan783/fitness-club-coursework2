from collections.abc import Mapping

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.models import Member
from app.services import INTEGRITY_DETAIL, persist

STARTS_AT = "2026-06-01T10:00:00Z"


def create(client: TestClient, resource: str, **payload: object) -> dict:
    response = client.post(f"/v1/{resource}", json=payload)
    assert response.status_code == 201, response.text
    body = response.json()
    assert "id" in body
    assert "created_at" in body
    return body


def test_health_queries_database(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "up"}


def test_docs_and_openapi_list_resources(client: TestClient) -> None:
    docs = client.get("/docs")
    assert docs.status_code == 200
    schema = client.get("/openapi.json")
    assert schema.status_code == 200
    paths = schema.json()["paths"]
    for path in (
        "/health",
        "/v1/members",
        "/v1/trainers",
        "/v1/halls",
        "/v1/workouts",
        "/v1/bookings",
    ):
        assert path in paths


def test_member_crud_partial_update_and_not_found(client: TestClient) -> None:
    created = create(
        client,
        "members",
        full_name="Анна Смирнова",
        email="anna@example.com",
        phone="79001112233",
    )
    url = f"/v1/members/{created['id']}"
    assert set(created) == {"id", "full_name", "email", "phone", "created_at"}

    listed = client.get("/v1/members")
    assert listed.status_code == 200
    assert [row["id"] for row in listed.json()] == [created["id"]]

    renamed = client.patch(url, json={"full_name": "Анна Иванова"})
    assert renamed.status_code == 200
    body = renamed.json()
    assert body["full_name"] == "Анна Иванова"
    assert body["email"] == "anna@example.com"
    assert body["phone"] == "79001112233"

    cleared = client.patch(url, json={"phone": None})
    assert cleared.status_code == 200
    assert cleared.json()["phone"] is None
    assert cleared.json()["full_name"] == "Анна Иванова"

    unchanged = client.patch(url, json={})
    assert unchanged.status_code == 200
    assert unchanged.json()["email"] == "anna@example.com"

    deleted = client.delete(url)
    assert deleted.status_code == 204
    assert deleted.content == b""
    missing = client.get(url)
    assert missing.status_code == 404
    assert missing.json() == {"detail": "Клиент не найден"}


@pytest.mark.parametrize(
    ("resource", "payload", "field", "new_value"),
    [
        (
            "trainers",
            {
                "full_name": "Игорь Волков",
                "email": "igor@example.com",
                "specialization": "силовые",
            },
            "specialization",
            "функциональный тренинг",
        ),
        (
            "halls",
            {"name": "Большой зал", "capacity": 20, "description": "Свободные веса"},
            "description",
            None,
        ),
    ],
)
def test_trainer_and_hall_crud(
    client: TestClient,
    resource: str,
    payload: Mapping[str, object],
    field: str,
    new_value: object,
) -> None:
    created = create(client, resource, **payload)
    url = f"/v1/{resource}/{created['id']}"
    updated = client.patch(url, json={field: new_value})
    assert updated.status_code == 200
    assert updated.json()[field] == new_value
    assert all(
        updated.json()[key] == value for key, value in payload.items() if key != field
    )
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


def test_validation_and_conflicts_do_not_leak_database_text(client: TestClient) -> None:
    assert (
        client.post(
            "/v1/members", json={"full_name": "", "email": "a@b.co"}
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/v1/members",
            json={"full_name": "Анна", "email": "не почта"},
        ).status_code
        == 422
    )
    member_id = create(client, "members", full_name="Анна", email="anna@example.com")[
        "id"
    ]
    assert (
        client.patch(f"/v1/members/{member_id}", json={"full_name": None}).status_code
        == 422
    )
    duplicate = client.post(
        "/v1/members",
        json={"full_name": "Другая Анна", "email": "anna@example.com"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == INTEGRITY_DETAIL
    lowered = duplicate.text.lower()
    assert "psycopg" not in lowered
    assert "duplicate key" not in lowered
    assert "detail:" not in lowered

    hall = create(client, "halls", name="Зал", capacity=10)
    assert (
        client.post("/v1/halls", json={"name": "Зал", "capacity": 5}).status_code == 409
    )
    assert (
        client.post("/v1/halls", json={"name": "Малый", "capacity": 0}).status_code
        == 422
    )

    missing_hall = client.post(
        "/v1/workouts",
        json={
            "hall_id": hall["id"] + 1000,
            "title": "Йога",
            "starts_at": STARTS_AT,
            "duration_minutes": 45,
            "capacity": 5,
        },
    )
    assert missing_hall.status_code == 409
    assert "foreign key" not in missing_hall.text.lower()
    bad_status = client.post(
        "/v1/workouts",
        json={
            "hall_id": hall["id"],
            "title": "Йога",
            "starts_at": STARTS_AT,
            "duration_minutes": 45,
            "capacity": 5,
            "status": "unknown",
        },
    )
    assert bad_status.status_code == 422
    too_big = client.post(
        "/v1/workouts",
        json={
            "hall_id": hall["id"],
            "title": "Йога",
            "starts_at": STARTS_AT,
            "duration_minutes": 45,
            "capacity": 11,
        },
    )
    assert too_big.status_code == 409
    assert too_big.json()["detail"] == "Вместимость занятия больше вместимости зала"

    again = client.post(
        "/v1/members",
        json={"full_name": "Борис", "email": "boris@example.com"},
    )
    assert again.status_code == 201


def test_filters_capacity_and_foreign_key_rules(client: TestClient) -> None:
    hall = create(client, "halls", name="Зал йоги", capacity=12)
    other_hall = create(client, "halls", name="Зал бокса", capacity=8)
    trainer = create(
        client,
        "trainers",
        full_name="Мария",
        email="maria@example.com",
        specialization="йога",
    )
    other_trainer = create(
        client,
        "trainers",
        full_name="Пётр",
        email="petr@example.com",
        specialization="бокс",
    )
    workout = create(
        client,
        "workouts",
        hall_id=hall["id"],
        trainer_id=trainer["id"],
        title="Утренняя йога",
        starts_at=STARTS_AT,
        duration_minutes=60,
        capacity=1,
    )
    strength = create(
        client,
        "workouts",
        hall_id=hall["id"],
        trainer_id=other_trainer["id"],
        title="Силовая",
        starts_at=STARTS_AT,
        duration_minutes=45,
        capacity=8,
    )
    other = create(
        client,
        "workouts",
        hall_id=other_hall["id"],
        trainer_id=other_trainer["id"],
        title="Бокс",
        starts_at=STARTS_AT,
        duration_minutes=50,
        capacity=2,
        status="completed",
    )
    member = create(client, "members", full_name="Анна", email="anna@example.com")
    other_member = create(client, "members", full_name="Олег", email="oleg@example.com")
    booking = create(
        client,
        "bookings",
        workout_id=workout["id"],
        member_id=member["id"],
    )

    filtered = client.get(
        "/v1/workouts",
        params={
            "hall_id": hall["id"],
            "trainer_id": trainer["id"],
            "status": "scheduled",
        },
    )
    assert filtered.status_code == 200
    assert [row["id"] for row in filtered.json()] == [workout["id"]]
    bookings = client.get(
        "/v1/bookings",
        params={"workout_id": workout["id"], "member_id": member["id"]},
    )
    assert [row["id"] for row in bookings.json()] == [booking["id"]]

    full = client.post(
        "/v1/bookings",
        json={"workout_id": workout["id"], "member_id": other_member["id"]},
    )
    assert full.status_code == 409
    assert full.json()["detail"] == "На занятии нет свободных мест"
    duplicate = client.post(
        "/v1/bookings",
        json={"workout_id": other["id"], "member_id": member["id"]},
    )
    assert duplicate.status_code == 409
    assert (
        duplicate.json()["detail"]
        == "Записаться можно только на запланированное занятие"
    )

    assert client.delete(f"/v1/trainers/{trainer['id']}").status_code == 204
    assert client.get(f"/v1/workouts/{workout['id']}").json()["trainer_id"] is None

    assert client.delete(f"/v1/halls/{hall['id']}").status_code == 409
    assert client.get(f"/v1/halls/{hall['id']}").status_code == 200
    assert client.delete(f"/v1/members/{member['id']}").status_code == 409
    assert client.get(f"/v1/members/{member['id']}").status_code == 200

    shrunk = client.patch(f"/v1/halls/{hall['id']}", json={"capacity": 7})
    assert shrunk.status_code == 409
    assert shrunk.json()["detail"] == "В зале есть занятие с большей вместимостью"
    create(
        client,
        "bookings",
        workout_id=strength["id"],
        member_id=member["id"],
    )
    create(
        client,
        "bookings",
        workout_id=strength["id"],
        member_id=other_member["id"],
    )
    overcrowded = client.patch(f"/v1/workouts/{strength['id']}", json={"capacity": 1})
    assert overcrowded.status_code == 409
    assert overcrowded.json()["detail"] == "Вместимость меньше числа текущих записей"

    assert client.delete(f"/v1/workouts/{workout['id']}").status_code == 204
    assert client.get(f"/v1/bookings/{booking['id']}").status_code == 404
    assert client.delete(f"/v1/members/{member['id']}").status_code == 409
    assert client.delete(f"/v1/workouts/{strength['id']}").status_code == 204
    assert client.delete(f"/v1/members/{member['id']}").status_code == 204
    assert client.delete(f"/v1/halls/{hall['id']}").status_code == 204


def test_rollback_keeps_session_usable(db_engine: Engine) -> None:
    connection = db_engine.connect()
    transaction = connection.begin()
    db = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        persist(db, Member(full_name="Анна", email="anna@example.com"))
        with pytest.raises(HTTPException) as caught:
            persist(db, Member(full_name="Копия", email="anna@example.com"))
        assert caught.value.status_code == 409
        assert caught.value.detail == INTEGRITY_DETAIL
        saved = persist(db, Member(full_name="Борис", email="boris@example.com"))
        assert saved.id is not None
    finally:
        db.close()
        transaction.rollback()
        connection.close()
