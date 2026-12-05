import pytest
from fastapi.testclient import TestClient


def create(client: TestClient, resource: str, **payload) -> int:
    response = client.post(f"/v1/{resource}", json=payload)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "up"}


@pytest.mark.parametrize(
    ("resource", "payload", "field", "new_value"),
    [
        (
            "projects",
            {"name": "Course", "description": "Notes"},
            "name",
            "Updated course",
        ),
        (
            "users",
            {"name": "Student", "email": "student@example.org"},
            "name",
            "Updated name",
        ),
        ("labels", {"name": "Bug", "color": "#FF0000"}, "color", None),
    ],
)
def test_independent_resource_crud(client, resource, payload, field, new_value):
    record_id = create(client, resource, **payload)
    url = f"/v1/{resource}/{record_id}"

    assert client.get(url).json()[field] == payload[field]
    assert [row["id"] for row in client.get(f"/v1/{resource}").json()] == [record_id]
    response = client.patch(url, json={field: new_value})
    assert response.status_code == 200
    assert response.json()[field] == new_value
    assert all(
        response.json()[key] == value for key, value in payload.items() if key != field
    )

    response = client.delete(url)
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(url).status_code == 404


def test_validation_and_conflicts(client: TestClient) -> None:
    project_id = create(client, "projects", name="Course")
    assert (
        client.patch(f"/v1/projects/{project_id}", json={"name": None}).status_code
        == 422
    )
    assert client.post("/v1/projects", json={"name": ""}).status_code == 422

    create(client, "users", name="First", email="student@example.org")
    duplicate = client.post(
        "/v1/users", json={"name": "Second", "email": "student@example.org"}
    )
    assert duplicate.status_code == 409
    create(client, "labels", name="Bug")
    assert client.post("/v1/labels", json={"name": "Bug"}).status_code == 409
    assert (
        client.post(
            "/v1/tasks", json={"project_id": project_id + 1, "title": "X"}
        ).status_code
        == 409
    )
    invalid_status = client.post(
        "/v1/tasks", json={"project_id": project_id, "title": "X", "status": "unknown"}
    )
    assert invalid_status.status_code == 422
    create(client, "tasks", project_id=project_id, title="Valid task")


def test_tasks_comments_filters_and_foreign_keys(client: TestClient) -> None:
    project_id = create(client, "projects", name="Course")
    assignee_id = create(client, "users", name="Assignee", email="assignee@example.org")
    author_id = create(client, "users", name="Author", email="author@example.org")
    label_id = create(client, "labels", name="Bug")
    task_id = create(
        client,
        "tasks",
        project_id=project_id,
        title="Fix",
        assignee_id=assignee_id,
        label_id=label_id,
    )
    other_task = create(
        client, "tasks", project_id=project_id, title="Other", status="done"
    )
    comment_id = create(
        client, "comments", task_id=task_id, author_id=author_id, body="In progress"
    )
    other_comment = create(
        client, "comments", task_id=other_task, author_id=assignee_id, body="Done"
    )
    task_url = f"/v1/tasks/{task_id}"
    comment_url = f"/v1/comments/{comment_id}"

    assert client.get(task_url).json()["status"] == "open"
    assert client.get(comment_url).json()["body"] == "In progress"
    filtered_tasks = client.get(
        "/v1/tasks", params={"project_id": project_id, "status": "open"}
    )
    assert [task["id"] for task in filtered_tasks.json()] == [task_id]
    filtered_comments = client.get(
        "/v1/comments", params={"task_id": task_id, "author_id": author_id}
    )
    assert [comment["id"] for comment in filtered_comments.json()] == [comment_id]
    assert (
        client.patch(task_url, json={"priority": "high"}).json()["priority"] == "high"
    )
    assert client.patch(comment_url, json={"body": "Ready"}).json()["body"] == "Ready"

    assert client.delete(f"/v1/users/{author_id}").status_code == 409
    assert client.delete(f"/v1/comments/{other_comment}").status_code == 204
    assert client.delete(f"/v1/tasks/{other_task}").status_code == 204
    assert client.delete(f"/v1/users/{assignee_id}").status_code == 204
    assert client.delete(f"/v1/labels/{label_id}").status_code == 204
    task = client.get(task_url).json()
    assert task["assignee_id"] is None
    assert task["label_id"] is None
    assert client.delete(f"/v1/projects/{project_id}").status_code == 204
    assert client.get(task_url).status_code == 404
    assert client.get(comment_url).status_code == 404
    assert client.delete(f"/v1/users/{author_id}").status_code == 204
