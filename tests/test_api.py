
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

