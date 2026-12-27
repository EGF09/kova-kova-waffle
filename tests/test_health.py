import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from src.db import get_engine
from src.main import app


@pytest.fixture
def client():
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_health_ok_with_real_database(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_health_returns_503_when_database_is_unreachable(client):
    unreachable = create_engine(
        "postgresql+psycopg://x:x@127.0.0.1:1/x", connect_args={"connect_timeout": 1}
    )
    app.dependency_overrides[get_engine] = lambda: unreachable

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "unreachable"}


def test_home_page_is_served(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "Kova Kova Waffle" in response.text
