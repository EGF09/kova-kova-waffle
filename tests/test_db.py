import pytest

from src.db import get_engine, normalize_url


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+psycopg"])
def test_normalize_url_uses_psycopg(scheme):
    assert normalize_url(f"{scheme}://u:p@db/waffle") == "postgresql+psycopg://u:p@db/waffle"


def test_missing_database_url_is_reported(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        get_engine.__wrapped__()
