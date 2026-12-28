"""Chrome üzerinden FastAPI ve test PostgreSQL şemasını birlikte sınar."""

from random import Random
from urllib.parse import urlsplit

import pytest
from sqlalchemy import update

from src.api import routes
from src.db import get_engine
from src.db.models import Player

pw = pytest.importorskip("playwright.sync_api")


@pytest.fixture
def cafe(client, clock, monkeypatch):
    monkeypatch.setattr(routes, "SystemRandom", lambda: Random(42))

    def dispatch(route):
        request = route.request
        url = urlsplit(request.url)
        if url.hostname != "waffle.test":
            route.abort()
            return
        headers = {
            k: v for k, v in request.headers.items() if k in ("authorization", "content-type")
        }
        response = client.request(
            request.method, f"{url.path}?{url.query}", headers=headers, content=request.post_data
        )
        route.fulfill(
            status=response.status_code,
            body=response.content,
            content_type=response.headers["content-type"],
        )

    with pw.sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1366, "height": 768}, has_touch=True)
        page.set_default_timeout(4000)
        page.route("**/*", dispatch)
        page.clock.install(time=clock.now)
        page.clock.pause_at(clock.now.timestamp() * 1000 + 1000)
        page.goto("http://waffle.test/")
        page.locator(".guide summary").click()
        assert page.locator(".guide ol").is_visible()
        page.locator(".guide summary").click()
        page.locator(".board .empty, .board .ranking").wait_for()
        page.locator("#nickname").fill("TubaTest")
        page.get_by_text("Oyuna başla").click()
        page.locator(".shop").wait_for()
        yield page
        browser.close()


def advance(page, clock, seconds):
    clock.advance(seconds)
    page.clock.fast_forward(seconds * 1000)


def start(page, clock):
    page.get_by_text("Hepsinden birer tane ekle").click()
    page.locator(".checkout .primary").click()
    page.locator(".cafe").wait_for()
    advance(page, clock, 3)
    page.locator(".ticket:visible").first.wait_for()


def test_baking_and_capacity_errors(cafe, clock):
    start(cafe, clock)
    cafe.locator(".bake").click()
    cafe.locator(".bake").click()
    assert "çiğ" in cafe.locator(".feedback").inner_text()
    advance(cafe, clock, 8)
    cafe.locator(".bake").click()
    assert "yandı" in cafe.locator(".feedback").inner_text()
    cafe.locator(".sizes button").first.click()
    cafe.locator(".pantry button").first.click()
    cafe.locator(".pantry button").first.click()
    assert "bitti" in cafe.locator(".feedback").inner_text()
    for i in range(1, 4):
        cafe.locator(".pantry button").nth(i).click()
    assert "Kova doldu" in cafe.locator(".feedback").inner_text()
    cafe.get_by_text("Son katı çıkar").click()
    assert cafe.locator(".cup span > .ingredient-icon").count() == 2
    cafe.set_viewport_size({"width": 390, "height": 844})
    assert cafe.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_five_days(cafe, clock):
    for day in range(1, 6):
        start(cafe, clock)
        cafe.locator(".bake").click()
        order = cafe.locator(".ticket:visible").first
        size = order.locator(".ticket-title").inner_text().split(" · ")[1].split()[0]
        cafe.locator(".sizes button").filter(has_text=size).click()
        for _ in range(order.locator(".recipe .ingredient-icon").count()):
            cafe.locator(".pantry .needed").first.click()
        assert not cafe.locator(".pantry .needed").count()
        advance(cafe, clock, 5)
        cafe.locator(".bake").click()
        cafe.get_by_text("Servis et", exact=True).click()
        cafe.get_by_text("Servis tamam!", exact=False).wait_for()
        cafe.locator(".desk:not([inert])").wait_for(state="attached")
        advance(cafe, clock, 300)
        cafe.locator(".receipt").wait_for()
        assert cafe.locator(".receipt .served").count() == 1
        if day < 5:
            cafe.locator(".after button").click()
    cafe.locator(".ranking .mine").wait_for()
    assert "TubaTest" in cafe.locator(".mine").inner_text()


def test_upgrade_effects(cafe, clock):
    # Yalnızca bu test oyuncusunun başlangıç bütçesini artır.
    key = cafe.evaluate("localStorage.getItem('waffle-token')")
    with get_engine().begin() as db:
        db.execute(
            update(Player).where(Player.token_hash == routes.hash_token(key)).values(money=700)
        )
    cafe.reload()
    for i in range(3):
        cafe.locator(".upgrades button").nth(i).click()
        pw.expect(cafe.locator(".upgrades button").nth(i)).to_have_text("Alındı")
    start(cafe, clock)
    assert cafe.locator(".ticket:visible strong").first.inner_text() == "67 sn"
    advance(cafe, clock, 25)
    assert cafe.locator(".ticket:visible").count() == 3
    for i in range(2):
        cafe.locator(".stations button").nth(i).click()
        cafe.locator(".bake").click()
    cafe.locator(".ticket:visible").nth(2).click()
    assert "2/2 makine dolu" in cafe.locator(".desk").inner_text()
    advance(cafe, clock, 2)
    assert cafe.locator(".stations button").filter(has_text="Makineden al!").count() == 2
    cafe.get_by_text("Çöpe at").click()
    assert "1/2 makine dolu" in cafe.locator(".desk").inner_text()
    cafe.locator(".stations button").first.click()
    assert "Tam pişmiş" in cafe.locator(".desk").inner_text()


def test_restaurant(cafe, clock):
    start(cafe, clock)
    advance(cafe, clock, 25)
    visitors = cafe.locator(".visitor:not(.leaving)")
    assert visitors.count() == 3
    cafe.get_by_role("button", name="2. müşteriyi seç").click()
    assert cafe.locator(".ticket:visible").nth(1).get_attribute("aria-pressed") == "true"
    chef = cafe.locator(".chef")
    assert chef.get_attribute("data-station") == "guest"
    cafe.locator(".bake").click()
    assert chef.get_attribute("data-station") == "oven"
    cafe.locator(".sizes button").first.click()
    assert chef.get_attribute("data-station") == "pantry"
    advance(cafe, clock, 20)
    assert cafe.get_by_role("button", name="1. müşteriyi seç").count() == 0
    cafe.emulate_media(reduced_motion="reduce")
    advance(cafe, clock, 13)
    assert cafe.get_by_role("button", name="2. müşteriyi seç").count() == 0
    assert visitors.count() <= 3


def test_drag_to_serve(cafe, clock):
    start(cafe, clock)
    advance(cafe, clock, 15)
    cafe.locator(".counter-iron").click()
    order = cafe.locator(".ticket:visible").first
    size = order.locator(".ticket-title").inner_text().split(" · ")[1].split()[0]
    cafe.locator(".sizes button").filter(has_text=size).click()
    cup = cafe.locator(".cup")
    for _ in range(order.locator(".recipe .ingredient-icon").count()):
        cafe.locator(".pantry .needed").first.drag_to(cup)
    assert cafe.locator(".pantry .needed").count() == 0
    advance(cafe, clock, 5)
    cafe.locator(".iron").click()
    assert cafe.locator(".waffle-pieces").is_visible()
    cafe.locator(".ticket:visible").nth(1).click()
    assert cafe.locator(".slice").count() == order.locator(".recipe .ingredient-icon").count()
    cup.drag_to(cafe.locator(".visitor").first)
    cafe.get_by_text("Servis tamam!", exact=False).wait_for()
    assert cafe.locator(".profit").is_visible()
    assert not cafe.locator(".carried").count()


def test_customer_expiry_preserves_station(cafe, clock):
    start(cafe, clock)
    advance(cafe, clock, 41)
    cafe.locator(".sizes button").last.click()
    cafe.locator(".pantry button").first.click()
    cafe.locator(".bake").click()
    cup = cafe.locator(".cup").element_handle()
    advance(cafe, clock, 5)
    assert cafe.locator('.ticket[data-ticket="0"]').is_hidden()
    assert cup.evaluate("node => node.isConnected")
    assert "Tam pişmiş" in cafe.locator(".desk").inner_text()
    cafe.locator(".bake").click()
    cafe.locator(".ticket:visible").last.click()
    advance(cafe, clock, 12)
    assert cafe.locator('.ticket[data-ticket="1"]').is_hidden()
    assert cafe.locator(".waffle-pieces").is_visible()
    assert cafe.locator(".slice").count() == 1
    assert cafe.locator(".pantry button b").first.inner_text() == "0"
    cafe.locator(".cup").drag_to(cafe.locator(".trash"))
    assert cafe.locator(".slice").count() == 0
    assert cafe.locator(".waffle-pieces").is_hidden()
    assert cafe.locator(".pantry button b").first.inner_text() == "1"


def test_cook_without_customer(cafe, clock):
    cafe.get_by_text("Hepsinden birer tane ekle").click()
    cafe.locator(".checkout .primary").click()
    cafe.locator(".bake").click()
    assert not cafe.locator(".ticket:visible").count()
    advance(cafe, clock, 5)
    cafe.locator(".bake").click()
    assert cafe.locator(".waffle-pieces").is_visible()


def test_sound_controls(cafe):
    cafe.locator(".audio-menu summary").click()
    fx = cafe.locator(".audio-menu button").first
    fx.click()
    assert fx.inner_text() == "Efektler kapalı"
    cafe.reload()
    cafe.locator(".audio-menu summary").click()
    assert fx.inner_text() == "Efektler kapalı"
    fx.click()
    assert fx.inner_text() == "Efektler açık"
    assert cafe.locator(".audio-menu button").last.is_disabled()


def test_touch_controls(cafe, clock):
    cafe.set_viewport_size({"width": 390, "height": 844})
    start(cafe, clock)
    cafe.locator(".iron").tap()
    advance(cafe, clock, 5)
    cafe.locator(".iron").tap()
    cafe.locator(".sizes button").last.tap()
    cafe.locator(".pantry .needed").first.tap()
    assert cafe.locator(".slice").count() == 1
    assert cafe.locator(".waffle-pieces").is_visible()
    assert cafe.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_special_customers_are_labelled(cafe, clock):
    seen = set()
    for day in range(1, 4):
        if day == 1:
            cafe.get_by_text("Hepsinden birer tane ekle").click()
        cafe.locator(".checkout .primary").click()
        cafe.locator(".cafe").wait_for()
        for _ in range(60):
            advance(cafe, clock, 5)
            if cafe.locator(".receipt").count():
                break
            for name in ("Aceleci", "Gurme"):
                if cafe.locator(".ticket:visible .kind").filter(has_text=name).count():
                    assert cafe.get_by_role("button", name=f"({name})").count()
                    seen.add((day, name))
        cafe.locator(".receipt").wait_for()
        cafe.locator(".after button").click()
    assert seen == {(2, "Aceleci"), (3, "Aceleci"), (3, "Gurme")}


def test_endless_mode(cafe, clock):
    # Kurulum beş günlük oyunu açar, giriş ekranına dönülür.
    cafe.evaluate("localStorage.removeItem('waffle-token')")
    cafe.reload()
    cafe.locator("#nickname").fill("SonsuzTest")
    cafe.get_by_role("button", name="Sonsuz mod").click()
    cafe.locator(".cafe").wait_for()
    assert cafe.locator(".shift h1").inner_text() == "Sonsuz mod"
    assert cafe.locator(".day-clock").inner_text() == "♥♥♥"
    assert set(cafe.locator(".pantry button b").all_inner_texts()) == {"∞"}
    assert cafe.locator(".stations button").count() == 2

    advance(cafe, clock, 3)
    for _ in range(3):
        order = cafe.locator(".ticket:visible").first
        order.wait_for()
        cafe.locator(".bake").click()
        size = order.locator(".ticket-title").inner_text().split(" · ")[1].split()[0]
        cafe.locator(".sizes button").filter(has_text=size).click()
        for _ in range(order.locator(".recipe .ingredient-icon").count()):
            cafe.locator(".pantry .needed").first.click()
        advance(cafe, clock, 5)
        cafe.locator(".bake").click()
        cafe.get_by_text("Servis et", exact=True).click()
        cafe.get_by_text("Servis tamam!", exact=False).wait_for()
        cafe.locator(".desk:not([inert])").wait_for(state="attached")
        advance(cafe, clock, 8)
    score = int(cafe.locator(".till .price").inner_text())
    assert score > 0
    cafe.reload()
    cafe.locator(".cafe").wait_for()
    assert cafe.locator(".day-clock").inner_text() == "♥♥♥"

    for _ in range(60):
        advance(cafe, clock, 4)
        if (
            cafe.locator(".day-clock").count() == 0
            or "♡" in cafe.locator(".day-clock").inner_text()
        ):
            break
    assert "bir can gitti" in cafe.locator(".feedback").inner_text()
    advance(cafe, clock, 300)
    cafe.locator(".receipt").wait_for()
    assert f"{score} puan" in cafe.locator(".receipt .total").inner_text()
    cafe.locator(".ranking .mine").wait_for()
    assert "SonsuzTest" in cafe.locator(".mine").inner_text()
    cafe.get_by_text("Yeni oyuna başla").click()
    cafe.locator(".board-tabs button").last.click()
    cafe.locator(".ranking").get_by_text("SonsuzTest").wait_for()
