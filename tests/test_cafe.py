"""Chrome üzerinden FastAPI ve test PostgreSQL şemasını birlikte sınar."""

import re
from random import Random
from urllib.parse import urlsplit

import pytest
from sqlalchemy import update

from src.api import routes
from src.db import get_engine
from src.db.models import Order, Player, Stock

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
        page.get_by_text("Oyna", exact=True).click()
        page.locator(".guide summary").click()
        assert page.locator(".guide ol").is_visible()
        page.locator(".guide summary").click()
        page.locator(".board .empty, .board .ranking").wait_for()
        page.locator("#nickname").fill("TubaTest")
        page.get_by_text("Oyuna başla").click()
        page.locator(".shop").wait_for()
        yield page
        browser.close()


def resume(page):
    page.get_by_text("Oyna", exact=True).click()
    page.get_by_text("Devam et").click()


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
        # Alışveriş ekranı aceleciyi 2. günden, gurmeyi 3. günden itibaren haber verir.
        assert cafe.locator(".today .special").count() == min(day - 1, 2)
        expected = int(re.search(r"Bugün (\d+) müşteri", cafe.locator(".shop").inner_text())[1])
        start(cafe, clock)
        assert cafe.locator(".ticket").count() == expected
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
        if day > 1:  # İlk gün düşük puanla biter, sonrakiler iflası önler.
            with get_engine().begin() as db:
                db.execute(update(Order).where(Order.status == "open").values(stars=5))
        advance(cafe, clock, 300)
        cafe.locator(".receipt").wait_for()
        assert cafe.locator(".receipt .served").count() == 1
        assert cafe.locator(".receipt .served .stars").inner_text() == "★★★★★"
        pw.expect(cafe.locator(".receipt dl")).to_contain_text("Restoran puanı")
        if day == 1:
            pw.expect(cafe.locator(".receipt dl")).to_contain_text("★ 3,0 → ★ 2,4")
            assert "★ 2,4" in cafe.locator("#till").inner_text()
        assert cafe.locator(".risk").count() == (day == 1)
        if day < 5:
            cafe.locator(".after button").click()
            assert cafe.locator(".shop .risk").count() == (day == 1)
    cafe.locator(".ranking .mine").wait_for()
    assert "TubaTest" in cafe.locator(".mine").inner_text()
    assert "★" in cafe.locator(".mine .stars").inner_text()


def test_upgrade_effects(cafe, clock):
    # Yalnızca bu test oyuncusunun başlangıç bütçesini artır.
    key = cafe.evaluate("JSON.parse(localStorage.getItem('waffle-saves')).keys[0]")
    with get_engine().begin() as db:
        db.execute(
            update(Player).where(Player.token_hash == routes.hash_token(key)).values(money=700)
        )
    cafe.reload()
    resume(cafe)
    for i in range(3):
        cafe.locator(".upgrades button").nth(i).click()
        pw.expect(cafe.locator(".upgrades button").nth(i)).to_have_text("Alındı")
    start(cafe, clock)
    assert cafe.locator(".ticket:visible strong").first.inner_text() == "64 sn"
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
    assert "1. makine" in cafe.locator(".next").inner_text()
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
    music = cafe.locator(".audio-menu button").nth(1)
    assert music.inner_text() == "Müzik açık"
    music.click()
    cafe.locator(".audio-menu input[type=range]").fill("15")
    cafe.reload()
    cafe.locator(".audio-menu summary").click()
    assert music.inner_text() == "Müzik kapalı"
    assert cafe.locator(".audio-menu input[type=range]").input_value() == "15"


def test_empty_sections_are_not_written(cafe, clock):
    """Uyarı ve özel müşteri yokken yerlerine "null" yazılmaz, düzen kaymaz."""
    assert "null" not in cafe.locator("#screen").inner_text()
    counter = cafe.locator(".counter").bounding_box()
    upgrades = cafe.locator(".upgrades").bounding_box()
    assert counter["x"] < upgrades["x"]
    assert counter["y"] == upgrades["y"]
    start(cafe, clock)
    advance(cafe, clock, 600)
    cafe.locator(".receipt").wait_for()
    assert "null" not in cafe.locator("#screen").inner_text()


def test_theme_choice(cafe):
    """Seçim yapılmadıysa görünüm cihaza uyar. Yapılan seçim sayfa yenilenince kalır."""
    root = cafe.locator("html")
    pw.expect(root).to_have_attribute("data-theme", "light")
    light = cafe.evaluate("getComputedStyle(document.querySelector('.counter')).backgroundColor")
    cafe.emulate_media(color_scheme="dark")
    pw.expect(root).to_have_attribute("data-theme", "dark")
    dark = cafe.evaluate("getComputedStyle(document.querySelector('.counter')).backgroundColor")
    assert dark != light

    cafe.locator(".audio-menu summary").click()
    cafe.locator("[data-theme-choice=light]").click()
    pw.expect(root).to_have_attribute("data-theme", "light")
    cafe.emulate_media(color_scheme="light")
    cafe.locator("[data-theme-choice=dark]").click()
    cafe.reload()
    pw.expect(root).to_have_attribute("data-theme", "dark")
    pw.expect(cafe.locator("[data-theme-choice=dark]")).to_have_attribute("aria-pressed", "true")


def test_sounds_help_the_player(cafe, clock):
    """Çan waffle hazır olunca, tik tak sabır azalınca birer kez çalar. Gün melodiyle biter."""
    cafe.evaluate("localStorage.setItem('waffle-music', 'off')")
    cafe.reload()
    cafe.evaluate("""() => {
        window.tones = [];
        const original = AudioParam.prototype.setValueAtTime;
        AudioParam.prototype.setValueAtTime = function (value, time) {
            window.tones.push(Math.round(value));
            return original.call(this, value, time);
        };
    }""")

    def heard(frequency):
        return cafe.evaluate("f => window.tones.filter(tone => tone === f).length", frequency)

    resume(cafe)
    start(cafe, clock)
    cafe.locator(".bake").click()
    advance(cafe, clock, 2)
    assert heard(2090) == 0
    advance(cafe, clock, 3)
    advance(cafe, clock, 1)
    assert heard(2090) == 2  # çift çan
    assert heard(784) == 0
    advance(cafe, clock, 29)
    advance(cafe, clock, 1)
    assert heard(784) == 2  # tik tak
    cafe.evaluate("window.tones.length = 0")
    advance(cafe, clock, 300)
    cafe.locator(".receipt").wait_for()
    assert heard(988) == 1  # gün sonu melodisinin ikinci notası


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


def test_cart_reset(cafe):
    add_all = cafe.get_by_text("Hepsinden birer tane ekle")
    counts = cafe.locator(".counter output")
    toppings = cafe.get_by_role("button", name="Süslemeler: sepeti sıfırla")
    everything = cafe.get_by_role("button", name="Bütün sepeti sıfırla")
    assert everything.is_disabled()
    add_all.click()
    add_all.click()
    toppings.click()
    assert counts.all_inner_texts() == ["2"] * 7 + ["0"] * 3
    assert toppings.is_disabled()
    everything.click()
    assert counts.all_inner_texts() == ["0"] * 10
    assert "Kasa\n140 ₺" in cafe.locator("#till").inner_text()


def test_oven_title_is_not_covered(cafe, clock):
    cafe.emulate_media(reduced_motion="reduce")  # Ölçümden önce kapak hareketi bitmiş olsun.
    start(cafe, clock)
    cafe.locator(".bake").click()
    advance(cafe, clock, 5)
    for width, height in ((1440, 900), (1366, 768), (390, 844)):
        cafe.set_viewport_size({"width": width, "height": height})
        title = cafe.locator(".desk h2").first.bounding_box()
        lid = cafe.locator(".iron .lid").bounding_box()
        assert title["y"] + title["height"] <= lid["y"]


def test_last_result_stays_before_receipt(cafe, clock):
    start(cafe, clock)
    last = cafe.locator('.ticket[data-ticket="4"]')
    while not (last.is_visible() and cafe.locator(".ticket:visible").count() == 1):
        advance(cafe, clock, 1)
    cafe.locator(".bake").click()
    size = last.locator(".ticket-title").inner_text().split(" · ")[1].split()[0]
    cafe.locator(".sizes button").filter(has_text=size).click()
    for _ in range(last.locator(".recipe .ingredient-icon").count()):
        cafe.locator(".pantry .needed").first.click()
    advance(cafe, clock, 5)
    cafe.locator(".bake").click()
    cafe.get_by_text("Servis et", exact=True).click()
    cafe.get_by_text("Servis tamam!", exact=False).wait_for()
    advance(cafe, clock, 1)
    assert "Servis tamam!" in cafe.locator(".feedback").inner_text()
    assert not cafe.locator(".receipt").count()
    advance(cafe, clock, 3)
    cafe.locator(".receipt").wait_for()


def test_title_screen(cafe, clock):
    """Yarım oyun açılıştan sürer, açık günde ise açılış oyuncuyu bekletmez."""
    cafe.reload()
    cafe.get_by_role("button", name="Nasıl oynanır?").click()
    assert cafe.locator("dialog[open] li").count() == 4
    cafe.get_by_role("button", name="Kapat").click()
    cafe.get_by_role("button", name="Liderlik tablosu").click()
    cafe.locator("dialog[open]").get_by_text("Henüz 5 günü bitiren yok", exact=False).wait_for()
    cafe.keyboard.press("Escape")
    cafe.set_viewport_size({"width": 360, "height": 640})
    assert cafe.evaluate("document.documentElement.scrollWidth <= innerWidth")
    resume(cafe)
    cafe.locator(".shop").wait_for()
    start(cafe, clock)
    cafe.reload()
    cafe.locator(".ticket:visible").first.wait_for()


def test_title_waits_for_sleeping_server(cafe):
    cafe.route("**/health", lambda route: route.abort())
    cafe.reload()
    cafe.get_by_text("Kafe açılıyor").wait_for()
    assert cafe.locator(".play").is_disabled()
    # İkinci deneme de başarısız olunca açıklama çıkar.
    cafe.wait_for_function("document.querySelector('.title-links')")
    cafe.clock.run_for(3000)
    cafe.get_by_text("Sunucu uyanıyor", exact=False).wait_for()
    cafe.unroute("**/health")
    cafe.clock.run_for(3000)
    cafe.get_by_text("Oyna", exact=True).wait_for()
    assert cafe.locator(".play").is_enabled()


def new_game(page, slot, nickname):
    page.locator(".save-list li").nth(slot).get_by_text("Yeni oyun").click()
    page.locator("#nickname").fill(nickname)
    page.get_by_text("Oyuna başla").click()
    page.locator(".shop").wait_for()


def open_saves(page):
    page.locator(".audio-menu summary").click()
    page.get_by_text("Kayıtlar ve yeni oyun").click()


def test_three_saves(cafe, clock):
    """Üç oyun birbirine karışmaz, dolu kayıt silinmeden yeni oyun açılmaz."""
    rows = cafe.locator(".save-list li")
    cafe.locator(".upgrades button").first.wait_for()
    cafe.get_by_text("Hepsinden birer tane ekle").click()
    cafe.get_by_text("Yalnızca al").click()
    cafe.locator(".till").get_by_text("103 ₺").wait_for()
    open_saves(cafe)
    rows.nth(0).get_by_text("103 ₺", exact=False).wait_for()
    new_game(cafe, 1, "İkinci")
    open_saves(cafe)
    new_game(cafe, 2, "Üçüncü")
    cafe.reload()
    cafe.get_by_text("Oyna", exact=True).click()
    cafe.get_by_text("Üç kayıt da dolu", exact=False).wait_for()
    assert cafe.get_by_text("Yeni oyun", exact=True).count() == 0
    cafe.set_viewport_size({"width": 360, "height": 640})
    assert cafe.evaluate("document.documentElement.scrollWidth <= innerWidth")

    rows.nth(0).get_by_text("Devam et").click()
    cafe.locator(".till").get_by_text("103 ₺").wait_for()

    open_saves(cafe)
    rows.nth(1).get_by_text("Sil").click()
    cafe.get_by_text("Vazgeç").click()
    assert rows.nth(1).get_by_text("İkinci").is_visible()
    rows.nth(1).get_by_text("Sil").click()
    cafe.get_by_text("Kaydı sil").click()
    rows.nth(1).get_by_text("Boş").wait_for()
    assert rows.nth(0).get_by_text("TubaTest").is_visible()
    assert rows.nth(2).get_by_text("Üçüncü").is_visible()


def test_leaving_open_day_asks_first(cafe, clock):
    """Açık günden çıkış onay ister. Çıkılan günün fişi başka oyunun üstüne açılmaz."""
    start(cafe, clock)
    open_saves(cafe)
    cafe.get_by_text("Vazgeç").click()
    assert cafe.locator(".cafe").is_visible()
    open_saves(cafe)
    cafe.get_by_text("Kayıtlara git").click()
    cafe.get_by_text("gün açık, süre işliyor", exact=False).wait_for()
    new_game(cafe, 1, "Yeni")
    advance(cafe, clock, 300)
    advance(cafe, clock, 5)
    assert cafe.locator(".shop").is_visible()
    open_saves(cafe)
    cafe.locator(".save-list li").first.get_by_text("Devam et").click()
    cafe.locator(".receipt").wait_for()


def test_old_save_is_kept(cafe):
    """Tek kayıtlı sürümde başlayan oyun 1. kayda geçer."""
    cafe.evaluate("""() => {
        const { keys } = JSON.parse(localStorage.getItem("waffle-saves"));
        localStorage.clear();
        localStorage.setItem("waffle-token", keys[0]);
    }""")
    cafe.reload()
    resume(cafe)
    cafe.locator(".shop").wait_for()
    assert cafe.evaluate("localStorage.getItem('waffle-token')") is None


def test_missing_save_can_be_replaced(cafe):
    cafe.evaluate("""localStorage.setItem(
        "waffle-saves", JSON.stringify({ last: 0, keys: ["silinmis", null, null] }))""")
    cafe.reload()
    cafe.get_by_text("Oyna", exact=True).click()
    cafe.get_by_text("Kayıt bulunamadı").wait_for()
    cafe.get_by_text("Sil", exact=True).click()
    cafe.get_by_text("Kaydı sil").click()
    cafe.wait_for_function("document.querySelectorAll('.save-list .free').length === 3")
    new_game(cafe, 0, "Baştan")


def test_next_step_leads_through_order(cafe, clock):
    """Yalnızca parlayan düğmelere basan oyuncu siparişi doğru teslim eder."""
    start(cafe, clock)
    step = cafe.locator(".next")
    pw.expect(step).to_have_text("Pişirmeye başla")
    order = cafe.locator(".ticket:visible").first
    layers = order.locator(".recipe .ingredient-icon").count()
    size = order.locator(".ticket-title").inner_text().split(" · ")[1].split()[0]
    step.click()
    pw.expect(step).to_contain_text(size)
    assert cafe.locator(".desk .primary.idle").count() == 1
    step.click()
    for _ in range(layers):
        assert "needed" in step.get_attribute("class")
        step.click()
    assert step.count() == 0  # Waffle pişerken yapılacak iş yok.
    advance(cafe, clock, 5)
    pw.expect(step).to_have_text("Waffle’ı al")
    step.click()
    pw.expect(step).to_have_text("Servis et")
    assert cafe.locator(".desk .primary.idle").count() == 0
    step.click()
    cafe.get_by_text("Servis tamam!", exact=False).wait_for()
    assert "103 ₺" not in cafe.locator("#till").inner_text()


def test_next_step_fixes_wrong_layer(cafe, clock):
    """Dolu kovadaki yanlış malzeme, eksik olana yer açmak için çıkarılır."""
    start(cafe, clock)
    step = cafe.locator(".next")
    step.click()
    step.click()
    wrong = cafe.locator(".pantry button:not(.needed)").first
    wrong.click()
    cafe.locator(".pantry .needed").first.click()
    for left in (1, 0):  # Yanlış malzeme altta kaldığı için iki kat çıkar.
        pw.expect(step).to_have_text("Son katı çıkar")
        step.click()
        pw.expect(cafe.locator(".cup .slice")).to_have_count(left)
    assert "needed" in step.get_attribute("class")


def test_next_step_stops_without_stock(cafe, clock):
    """Kabul edilmeyecek kadar eksik kova için Servis et parlamaz, nedeni yazar."""
    cafe.locator(".counter .stepper button:last-child").first.click()
    cafe.locator(".checkout .primary").click()
    cafe.locator(".cafe").wait_for()
    advance(cafe, clock, 3)
    cafe.locator(".next").click()
    pw.expect(cafe.locator(".desk")).to_contain_text("malzeme yetmiyor")
    assert cafe.locator(".next").count() == 0


def test_desk_does_not_jump(cafe, clock):
    """Müşteri gelince tezgâh yerinden oynamaz."""
    cafe.get_by_text("Hepsinden birer tane ekle").click()
    cafe.locator(".checkout .primary").click()
    cafe.locator(".cafe .waiting").wait_for()
    before = cafe.locator(".desk").bounding_box()["y"]
    advance(cafe, clock, 3)
    cafe.locator(".ticket:visible").first.wait_for()
    assert abs(cafe.locator(".desk").bounding_box()["y"] - before) <= 3


def test_reduced_motion_keeps_still(cafe, clock):
    """Hareket azaltma açıkken halka görünür ama hiçbir şey oynamaz."""
    cafe.emulate_media(reduced_motion="reduce")
    start(cafe, clock)
    ring = "getComputedStyle(document.querySelector('.next'), '::after')"
    assert cafe.evaluate(ring + ".borderTopStyle") == "solid"
    cafe.get_by_text("Servis et", exact=True).click()
    pw.expect(cafe.locator(".feedback.warning")).to_be_visible()
    running = "document.getAnimations().filter(a => a.playState === 'running').length"
    assert cafe.evaluate(running) == 0


def test_endless_mode(cafe, clock):
    """Sonsuz oyun kendi kaydında sürer, can bitince kendi sıralamasına girer."""
    # Kurulum beş günlük oyunu 1. kayda açar, sonsuz oyun 2. kayda gider.
    cafe.locator(".shop").wait_for()
    open_saves(cafe)
    cafe.locator(".save-list li").nth(1).get_by_text("Yeni oyun").click()
    cafe.locator("#nickname").fill("SonsuzTest")
    cafe.get_by_role("button", name="Sonsuz mod").click()
    cafe.locator(".cafe").wait_for()
    assert cafe.locator(".shift h1").inner_text() == "Sonsuz mod"
    assert cafe.locator(".day-clock").inner_text() == "♥♥♥"
    assert set(cafe.locator(".pantry button b").all_inner_texts()) == {"∞"}
    assert cafe.locator(".stations button").count() == 2

    advance(cafe, clock, 3)
    for _ in range(3):
        step = cafe.locator(".next")
        cafe.locator(".ticket:visible").first.wait_for()
        layers = cafe.locator(".ticket[aria-pressed=true]:visible .ingredient-icon").count()
        for _ in range(layers + 2):  # Pişir, kovayı seç, malzemeleri ekle.
            step.click()
        advance(cafe, clock, 5)
        step.click()
        pw.expect(step).to_have_text("Servis et")
        step.click()
        cafe.get_by_text("Servis tamam!", exact=False).wait_for()
        cafe.locator(".desk:not([inert])").wait_for(state="attached")
        advance(cafe, clock, 8)
    score = cafe.locator(".till .price").inner_text()
    assert int(score.removesuffix(" ₺")) > 0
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
    assert score in cafe.locator(".receipt .total").inner_text()
    cafe.locator(".ranking .mine").wait_for()
    assert "SonsuzTest" in cafe.locator(".mine").inner_text()
    cafe.get_by_text("Yeni oyuna başla").click()
    cafe.get_by_text("Henüz 5 günü bitiren yok", exact=False).wait_for()
    cafe.locator(".board-tabs button").last.click()
    cafe.locator(".ranking").get_by_text("SonsuzTest").wait_for()
    open_saves(cafe)
    rows = cafe.locator(".save-list li")
    pw.expect(rows.nth(0)).to_contain_text("1. gün · Kasada 140 ₺")
    pw.expect(rows.nth(1)).to_contain_text(f"Sonsuz mod bitti · Toplam {score}")


def test_endless_ends_when_buckets_are_refused(cafe, clock):
    """Üçüncü ret oyunu bitirir, son mesaj sonuçtan önce okunabilir."""
    open_saves(cafe)
    cafe.locator(".save-list li").nth(1).get_by_text("Yeni oyun").click()
    cafe.locator("#nickname").fill("RetTest")
    cafe.get_by_role("button", name="Sonsuz mod").click()
    cafe.locator(".cafe").wait_for()
    advance(cafe, clock, 3)
    for lives in ("♥♥♡", "♥♡♡", "♡♡♡"):
        cafe.locator(".ticket:visible").first.wait_for()
        cafe.locator(".bake").click()
        cafe.locator(".sizes button").first.click()
        cafe.locator(".pantry button:not(.needed)").first.click()
        advance(cafe, clock, 5)
        cafe.locator(".bake").click()
        cafe.get_by_text("Servis et", exact=True).click()
        pw.expect(cafe.locator(".feedback")).to_contain_text("Bir can gitti")
        pw.expect(cafe.locator(".day-clock")).to_have_text(lives)
        if lives != "♡♡♡":
            advance(cafe, clock, 3)
    assert not cafe.locator(".receipt").count()
    advance(cafe, clock, 3)
    pw.expect(cafe.locator(".receipt")).to_contain_text("Kovayı almayan")


def test_two_low_rated_days_end_the_game(cafe, clock):
    for _ in range(2):
        start(cafe, clock)
        advance(cafe, clock, 300)
        cafe.locator(".receipt").wait_for()
        if cafe.locator(".risk").count():
            cafe.locator(".after button").click()
    pw.expect(cafe.locator(".after")).to_contain_text("Büfe iflas etti.")
    pw.expect(cafe.locator(".after")).to_contain_text("iki gün üst üste")
    cafe.reload()
    cafe.get_by_text("Oyna", exact=True).click()
    pw.expect(cafe.locator(".save-list")).to_contain_text("2. günde iflas etti")
    cafe.get_by_text("Sonucu gör").click()
    pw.expect(cafe.locator(".after")).to_contain_text("Büfe iflas etti.")
    cafe.get_by_text("Yeni oyuna başla").click()
    cafe.locator("#nickname").wait_for()


def test_refused_last_bucket_closes_the_cafe_early(cafe, clock):
    """Para ve malzeme bitince kalan müşteriler beklenmez."""
    start(cafe, clock)
    with get_engine().begin() as db:
        db.execute(update(Player).values(money=0))
        db.execute(update(Stock).where(Stock.ingredient != "milk_chocolate").values(quantity=0))
    cafe.locator(".sizes button").first.click()
    cafe.locator("[data-code=milk_chocolate]").click()
    cafe.locator(".bake").click()
    advance(cafe, clock, 5)
    cafe.locator(".bake").click()
    cafe.get_by_text("Servis et", exact=True).click()
    cafe.get_by_text("büfe kapanıyor", exact=False).wait_for()
    assert cafe.locator(".ticket:visible").count() == 0
    advance(cafe, clock, 5)
    pw.expect(cafe.locator(".after")).to_contain_text("Paran ve kullanabileceğin malzemen bitti.")
