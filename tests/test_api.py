
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db


@pytest.fixture(autouse=True)
def test_database():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    yield

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


client = TestClient(app)


def test_root():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "database": "connected"
    }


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

def test_patch_task():
    client.post(
        "/tasks",
        json={
            "title": "Learn Docker",
            "description": "Original description",
            "completed": False
        }
    )

    response = client.patch(
        "/tasks/1",
        json={"completed": True}
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Learn Docker"
    assert response.json()["description"] == "Original description"
    assert response.json()["completed"] is True


def test_patch_missing_task():
    response = client.patch(
        "/tasks/999",
        json={"completed": True}
    )

    assert response.status_code == 404


def test_patch_empty_body():
    client.post(
        "/tasks",
        json={"title": "Test task"}
    )

    response = client.patch("/tasks/1", json={})

    assert response.status_code == 400


def test_get_tasks_pagination():
    for number in range(5):
        client.post(
            "/tasks",
            json={"title": f"Task {number}"}
        )

    response = client.get("/tasks?skip=2&limit=2")

    assert response.status_code == 200
    assert response.json()["total"] == 5
    assert len(response.json()["tasks"]) == 2
    assert response.json()["skip"] == 2
    assert response.json()["limit"] == 2


def test_get_tasks_invalid_limit():
    response = client.get("/tasks?limit=500")

    assert response.status_code == 422


def test_get_tasks_negative_skip():
    response = client.get("/tasks?skip=-1")

    assert response.status_code == 422

def test_create_task_empty_title():
    response = client.post(
        "/tasks",
        json={"title": ""}
    )

    assert response.status_code == 422


def test_create_task_whitespace_title():
    response = client.post(
        "/tasks",
        json={"title": "   "}
    )

    assert response.status_code == 422


def test_create_task_title_too_long():
    response = client.post(
        "/tasks",
        json={"title": "A" * 201}
    )

    assert response.status_code == 422


def test_create_task_description_too_long():
    response = client.post(
        "/tasks",
        json={
            "title": "Valid title",
            "description": "A" * 2001
        }
    )

    assert response.status_code == 422


def test_create_task_title_is_trimmed():
    response = client.post(
        "/tasks",
        json={"title": "  Learn Docker  "}
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Learn Docker"

def test_health_database_failure():
    from unittest.mock import patch

    with patch(
        "app.main.Session.execute",
        side_effect=Exception("Database unavailable")
    ):
        response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["detail"]["status"] == "unhealthy"