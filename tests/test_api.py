
import pytest
from fastapi.testclient import TestClient
from api import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_missing_question(client):
    response = client.post("/ask", json={})

    assert response.status_code == 422


def test_short_question(client):
    response = client.post(
        "/ask",
        json={"question": "hi"}
    )

    assert response.status_code == 422


def test_long_question(client):
    response = client.post(
        "/ask",
        json={"question": "a" * 501}
    )

    assert response.status_code == 422


def test_wrong_question_type(client):
    response = client.post(
        "/ask",
        json={"question": 123}
    )

    assert response.status_code == 422

def test_database_ready(client):
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["database"] == "connected"
