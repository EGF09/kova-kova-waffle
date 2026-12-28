from datetime import UTC, datetime

import pytest
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from src.db import create_tables, get_engine, normalize_url
from src.db.models import GameDay, Order, Player


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+psycopg"])
def test_normalize_url_uses_psycopg(scheme):
    assert normalize_url(f"{scheme}://u:p@db/waffle") == "postgresql+psycopg://u:p@db/waffle"


def test_missing_database_url_is_reported(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        get_engine.__wrapped__()


def test_old_tables_get_new_columns():
    """Canlıdaki tablolar bu sütunlar olmadan kurulmuştu, eski kayıtlar korunmalı."""
    engine = get_engine()
    create_tables(engine)
    now = datetime(2026, 12, 28, tzinfo=UTC)
    with Session(engine) as db:
        player = Player(nickname="Eski", token_hash="eski-tablo", money=0, created_at=now)
        db.add(player)
        db.flush()
        day = GameDay(player_id=player.id, day_number=1, started_at=now, ends_at=now)
        db.add(day)
        db.flush()
        order = Order(
            game_day_id=day.id, bucket_size="small", ingredients=[], arrives_at=now, expires_at=now
        )
        db.add(order)
        db.commit()
        order_id, player_id = order.id, player.id
    with engine.begin() as connection:
        connection.exec_driver_sql("ALTER TABLE orders DROP COLUMN customer_type")
        connection.exec_driver_sql("ALTER TABLE orders DROP COLUMN stars")
        connection.exec_driver_sql("ALTER TABLE players DROP COLUMN mode")
        connection.exec_driver_sql("ALTER TABLE players DROP COLUMN broke_at")

    create_tables(engine)
    create_tables(engine)

    assert "customer_type" in {column["name"] for column in inspect(engine).get_columns("orders")}
    with Session(engine) as db:
        assert db.get_one(Order, order_id).customer_type == "normal"
        assert db.get_one(Order, order_id).stars is None
        assert db.get_one(Player, player_id).mode == "classic"
        assert db.get_one(Player, player_id).broke_at is None
