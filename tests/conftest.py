import os
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import make_url

from src.db import normalize_url

# Testler ayrı bir şemada çalışır, geliştirme verisine dokunmaz.
SCHEMA = "waffle_test"
_url = make_url(normalize_url(os.environ["DATABASE_URL"]))
os.environ["DATABASE_URL"] = _url.update_query_dict(
    {"options": f"-csearch_path={SCHEMA}"}
).render_as_string(hide_password=False)

from fastapi.testclient import TestClient  # noqa: E402

from src.api.routes import get_now  # noqa: E402
from src.db import get_engine  # noqa: E402
from src.main import app  # noqa: E402


class Clock:
    def __init__(self):
        self.now = datetime(2026, 12, 28, 12, 0, tzinfo=UTC)

    def advance(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)


class Game:
    """Bir oyuncunun istekleri."""

    def __init__(self, client: TestClient, clock: Clock, nickname: str = "Ege", mode="classic"):
        self.client = client
        self.clock = clock
        created = client.post("/api/players", json={"nickname": nickname, "mode": mode})
        assert created.status_code == 201, created.text
        self.headers = {"Authorization": f"Bearer {created.json()['token']}"}

    def post(self, path: str, body: dict | None = None):
        return self.client.post(f"/api{path}", json=body, headers=self.headers)

    def state(self) -> dict:
        return self.client.get("/api/state", headers=self.headers).json()

    def buy(self, items: list[str]) -> None:
        for item in items:
            response = self.post("/stock/purchases", {"ingredient": item, "quantity": 1})
            assert response.status_code == 200, response.text

    def start_day(self) -> list[dict]:
        response = self.post("/days")
        assert response.status_code == 201, response.text
        return response.json()["day"]["orders"]

    def wait_for(self, order: dict, seconds: float = 5) -> None:
        self.clock.now = datetime.fromisoformat(order["arrives_at"]) + timedelta(seconds=seconds)

    def finish_day(self) -> None:
        self.clock.now = datetime.fromisoformat(self.state()["day"]["ends_at"])

    def serve(self, order: dict, **changes):
        body = {
            "bucket_size": order["bucket_size"],
            "baked_ms": 4500,
            "ingredients": order["ingredients"],
        }
        return self.post(f"/orders/{order['id']}/serve", body | changes)


@pytest.fixture(scope="session", autouse=True)
def schema():
    with get_engine().begin() as connection:
        connection.exec_driver_sql(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE")
        connection.exec_driver_sql(f"CREATE SCHEMA {SCHEMA}")


@pytest.fixture
def client():
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def clock(client):
    clock = Clock()
    app.dependency_overrides[get_now] = lambda: clock.now
    return clock


@pytest.fixture
def game(client, clock):
    return Game(client, clock)


@pytest.fixture
def endless(client, clock):
    return Game(client, clock, mode="endless")


@pytest.fixture
def stocked(game):
    """Her siparişi karşılayacak stoğu olan oyuncu."""
    from sqlalchemy.orm import Session

    from src.api.routes import hash_token
    from src.db.models import Player, Stock

    token = game.headers["Authorization"].removeprefix("Bearer ")
    with Session(get_engine()) as db:
        player = db.query(Player).filter_by(token_hash=hash_token(token)).one()
        db.query(Stock).filter_by(player_id=player.id).update({"quantity": 50})
        db.commit()
    return game
