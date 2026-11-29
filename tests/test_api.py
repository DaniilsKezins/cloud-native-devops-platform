
import pytest
from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def reset_tasks():
    main.tasks.clear()
    main.next_task_id = 1

    yield

    main.tasks.clear()
    main.next_task_id = 1



def test_root():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_task():
    response = client.post(
        "/tasks",
        json={
            "title": "Learn Docker",
            "description": "Build my first container",
            "completed": False
        }
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Learn Docker"
    assert response.json()["id"] == 1


def test_get_tasks():
    client.post(
        "/tasks",
        json={"title": "Learn Kubernetes"}
    )

    response = client.get("/tasks")

    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_get_task():
    client.post(
        "/tasks",
        json={"title": "Learn Terraform"}
    )

    response = client.get("/tasks/1")

    assert response.status_code == 200
    assert response.json()["title"] == "Learn Terraform"


def test_get_missing_task():
    response = client.get("/tasks/999")

    assert response.status_code == 404


def test_update_task():
    client.post(
        "/tasks",
        json={"title": "Old title"}
    )

    response = client.put(
        "/tasks/1",
        json={
            "title": "New title",
            "description": "Updated description",
            "completed": True
        }
    )

    assert response.status_code == 200
    assert response.json()["title"] == "New title"
    assert response.json()["completed"] is True


def test_delete_task():
    client.post(
        "/tasks",
        json={"title": "Temporary task"}
    )

    response = client.delete("/tasks/1")

    assert response.status_code == 204
    assert client.get("/tasks/1").status_code == 404
