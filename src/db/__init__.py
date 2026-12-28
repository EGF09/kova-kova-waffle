"""PostgreSQL bağlantısı."""

import os
from collections.abc import Iterator
from functools import lru_cache
from threading import Lock

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from src.db.models import Base

_setup_lock = Lock()


def normalize_url(url: str) -> str:
    """Sunucuların verdiği postgres:// adreslerini psycopg sürücüsüne yönlendirir."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url.removeprefix(prefix)
    return url


@lru_cache
def get_engine() -> Engine:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL ortam değişkeni tanımlı değil.")
    return create_engine(
        normalize_url(url),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 3},
    )


def ping(engine: Engine) -> None:
    """Veritabanına ulaşılamıyorsa SQLAlchemyError fırlatır."""
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))


# create_all var olan tabloya sütun eklemez, sonradan eklenenler burada tamamlanır.
ADDED_COLUMNS = (
    "ALTER TABLE orders ADD COLUMN IF NOT EXISTS "
    "customer_type VARCHAR(10) NOT NULL DEFAULT 'normal'",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS mode VARCHAR(10) NOT NULL DEFAULT 'classic'",
    "ALTER TABLE orders ADD COLUMN IF NOT EXISTS stars INTEGER",
    "ALTER TABLE players ADD COLUMN IF NOT EXISTS broke_at TIMESTAMPTZ",
)


def create_tables(engine: Engine) -> None:
    """Eksik tabloları ve sütunları kurar."""
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        for statement in ADDED_COLUMNS:
            connection.execute(text(statement))


@lru_cache
def _session_factory() -> sessionmaker[Session]:
    engine = get_engine()
    create_tables(engine)
    return sessionmaker(engine)


def get_session() -> Iterator[Session]:
    # Tablolar ilk istekte kurulur. Böylece veritabanı geç açılsa da uygulama çökmez.
    with _setup_lock:
        factory = _session_factory()
    with factory() as session:
        yield session
