import re
from pathlib import Path

import pytest

from src.game.catalog import Bucket, Customer, Ingredient, Upgrade

WEB = Path(__file__).parent.parent / "src" / "web"


def test_page_files_are_served(client):
    page = client.get("/").text
    files = [name for name in re.findall(r'(?:href|src)="([^"]+)"', page) if "://" not in name]
    assert {"app.js", "style.css"} <= set(files)

    scripts = [name for name in files if name.endswith(".js")]
    for name in scripts:
        files += re.findall(r'from "\./([^"]+)"', client.get(f"/{name}").text)

    assert "cafe.js" in files
    for name in files:
        assert client.get(f"/{name}").status_code == 200, name


@pytest.mark.parametrize(
    ("file", "table", "codes"),
    [
        ("common.js", "BUCKETS", Bucket),
        ("common.js", "CUSTOMERS", Customer),
        ("common.js", "INGREDIENTS", Ingredient),
        ("common.js", "DRAWINGS", Ingredient),
        ("app.js", "UPGRADES", Upgrade),
    ],
)
def test_screen_knows_every_code(file, table, codes):
    """Sunucuya yeni bir kod eklenip ekranda unutulursa burada yakalanır."""
    source = (WEB / file).read_text(encoding="utf-8")
    body = re.search(rf"const {table} = {{(.*?)}};", source, re.S).group(1)

    assert set(re.findall(r"(\w+):", body)) >= set(codes)
