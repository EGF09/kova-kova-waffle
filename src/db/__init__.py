"""PostgreSQL bağlantısı."""

import os
from functools import lru_cache

from sqlalchemy import Engine, create_engine, text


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
