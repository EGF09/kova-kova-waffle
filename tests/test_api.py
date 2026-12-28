from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.exc import OperationalError

from src.db import get_engine, get_session
from src.db.models import Order, Player, Stock
from src.main import app
from tests.conftest import Game


def assert_error(response, status, code):
    assert (response.status_code, response.json()["code"]) == (status, code), response.text
    assert response.json()["message"]


def test_new_player_starts_with_money_and_empty_stock(game):
    state = game.state()

    assert state["money"] == 140
    assert set(state["stock"].values()) == {0}
    assert len(state["stock"]) == 10
    assert state["day"] is None


@pytest.mark.parametrize("nickname", ["", " a ", "x" * 21, "<script>", "a\x00b"])
def test_invalid_nickname_is_rejected(client, nickname):
    response = client.post("/api/players", json={"nickname": nickname})
    assert_error(response, 422, "INVALID_REQUEST")


def test_turkish_nickname_is_accepted(client):
    response = client.post("/api/players", json={"nickname": " Tuğba Işık "})
    assert response.json()["state"]["nickname"] == "Tuğba Işık"


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer yanlis"}])
def test_token_is_required(client, headers):
    assert_error(client.get("/api/state", headers=headers), 401, "INVALID_TOKEN")
    assert_error(client.post("/api/days", headers=headers), 401, "INVALID_TOKEN")


def test_buying_stock_spends_money(game):
    response = game.post("/stock/purchases", {"ingredient": "strawberry", "quantity": 5})

    assert response.json()["money"] == 120
    assert response.json()["stock"]["strawberry"] == 5


def test_stock_needs_enough_money(game):
    response = game.post("/stock/purchases", {"ingredient": "pistachio", "quantity": 24})

    assert_error(response, 409, "NOT_ENOUGH_MONEY")
    assert game.state()["money"] == 140
    assert game.state()["stock"]["pistachio"] == 0


@pytest.mark.parametrize("quantity", [0, -5])
def test_quantity_must_be_positive(game, quantity):
    response = game.post("/stock/purchases", {"ingredient": "kiwi", "quantity": quantity})
    assert_error(response, 422, "INVALID_REQUEST")


def test_upgrade_needs_enough_money(game):
    response = game.post("/upgrades", {"upgrade": "fast_machine"})

    assert_error(response, 409, "NOT_ENOUGH_MONEY")
    assert game.state()["upgrades"] == []


def earn(game, amount):
    """Kusursuz servis yaparak istenen paraya ulaşır, günü bitirir."""
    for index in range(len(game.start_day())):
        order = game.state()["day"]["orders"][index]
        game.wait_for(order)
        assert game.serve(order).json()["accepted"]
    assert game.state()["money"] >= amount


def test_upgrade_can_be_bought_only_once(stocked):
    earn(stocked, 240)

    bought = stocked.post("/upgrades", {"upgrade": "patient_customers"})

    assert bought.json()["upgrades"] == ["patient_customers"]
    assert_error(stocked.post("/upgrades", {"upgrade": "patient_customers"}), 409, "ALREADY_OWNED")


def test_shop_is_closed_during_the_day(game):
    game.start_day()

    purchase = {"ingredient": "banana", "quantity": 1}
    assert_error(game.post("/stock/purchases", purchase), 409, "DAY_IN_PROGRESS")
    assert_error(game.post("/upgrades", {"upgrade": "fast_machine"}), 409, "DAY_IN_PROGRESS")
    assert_error(game.post("/days"), 409, "DAY_IN_PROGRESS")


def test_correct_order_earns_money_and_uses_stock(stocked):
    order = stocked.start_day()[0]
    stocked.wait_for(order)

    result = stocked.serve(order).json()
    state = stocked.state()

    price = {"small": 30, "medium": 50, "large": 70}[order["bucket_size"]]
    assert result["accepted"]
    assert result["mistakes"] == 0
    assert result["payment"] == price
    assert result["tip"] > 0
    assert state["money"] == 140 + price + result["tip"]
    assert state["total_earned"] == price + result["tip"]
    assert all(state["stock"][item] == 49 for item in order["ingredients"])


def test_very_wrong_order_is_refused_by_customer(stocked):
    order = stocked.start_day()[0]
    stocked.wait_for(order)

    result = stocked.serve(order, ingredients=[]).json()

    assert result["accepted"] is False
    assert stocked.state()["money"] == 140
    assert_error(stocked.serve(order), 409, "ORDER_CLOSED")


def test_expired_order_is_rejected(stocked):
    order = stocked.start_day()[0]
    stocked.wait_for(order, seconds=60)

    assert_error(stocked.serve(order), 409, "ORDER_EXPIRED")
    assert stocked.state()["money"] == 140


def test_order_cannot_be_served_before_customer_arrives(stocked):
    order = stocked.start_day()[0]
    assert_error(stocked.serve(order), 409, "ORDER_NOT_ARRIVED")


def test_order_cannot_be_served_twice(stocked):
    order = stocked.start_day()[0]
    stocked.wait_for(order)
    money = stocked.serve(order).json()["money"]

    assert_error(stocked.serve(order), 409, "ORDER_CLOSED")
    assert stocked.state()["money"] == money


def test_only_one_of_simultaneous_servings_is_paid(stocked):
    order = stocked.start_day()[0]
    stocked.wait_for(order)
    count = 5
    barrier = Barrier(count)

    def serve(_):
        rival = Game.__new__(Game)
        rival.client, rival.headers = TestClient(app), stocked.headers
        barrier.wait()
        return rival.serve(order)

    with ThreadPoolExecutor(count) as pool:
        responses = list(pool.map(serve, range(count)))

    paid = [response.json() for response in responses if response.status_code == 200]
    assert len(paid) == 1
    assert stocked.state()["money"] == 140 + paid[0]["payment"] + paid[0]["tip"]


def test_missing_ingredients_cannot_be_used(game):
    order = game.start_day()[0]
    game.wait_for(order)

    assert_error(game.serve(order), 409, "OUT_OF_STOCK")
    assert game.state()["day"]["orders"][0]["status"] == "open"


@pytest.mark.parametrize(
    ("changes", "wait", "code"),
    [
        ({"baked_ms": 1000}, 5, "WAFFLE_RAW"),
        ({"baked_ms": 9000}, 10, "WAFFLE_BURNT"),
        ({"baked_ms": 6000}, 3, "INVALID_BAKE_TIME"),
        ({"bucket_size": "small", "ingredients": ["kiwi"] * 4}, 5, "BUCKET_OVERFLOW"),
    ],
)
def test_rule_violations_keep_order_open(stocked, changes, wait, code):
    order = stocked.start_day()[0]
    stocked.wait_for(order, seconds=wait)

    assert_error(stocked.serve(order, **changes), 422, code)
    assert stocked.state()["day"]["orders"][0]["status"] == "open"
    assert stocked.state()["stock"]["kiwi"] == 50


def test_waffle_prepared_before_arrival(stocked):
    order = stocked.start_day()[1]
    stocked.wait_for(order, seconds=0)
    response = stocked.serve(order, baked_ms=5000)
    assert response.status_code == 200
    assert response.json()["accepted"]


def test_serving_brings_the_next_customer_early(stocked, clock):
    first = stocked.start_day()[0]
    stocked.wait_for(first, seconds=3)
    before = stocked.state()["day"]
    assert stocked.serve(first).json()["accepted"]
    after = stocked.state()["day"]

    def at(value):
        return datetime.fromisoformat(value)

    old, new = before["orders"][1], after["orders"][1]
    assert old["id"] == new["id"]
    assert at(new["arrives_at"]) == clock.now + timedelta(seconds=2) < at(old["arrives_at"])
    assert at(new["expires_at"]) - at(new["arrives_at"]) == timedelta(seconds=43)
    assert at(after["ends_at"]) == max(at(order["expires_at"]) for order in after["orders"])
    assert at(after["ends_at"]) < at(before["ends_at"])


def test_refused_customer_also_makes_room(stocked, clock):
    first = stocked.start_day()[0]
    stocked.wait_for(first, seconds=3)
    assert stocked.serve(first, ingredients=[]).json()["accepted"] is False

    arrival = datetime.fromisoformat(stocked.state()["day"]["orders"][1]["arrives_at"])
    assert arrival == clock.now + timedelta(seconds=2)


def test_other_players_order_is_not_found(stocked, client, clock):
    order = stocked.start_day()[0]
    stocked.wait_for(order)

    assert_error(Game(client, clock, "Tuba").serve(order), 404, "ORDER_NOT_FOUND")


def set_open_stars(stars):
    """Kaçacak müşteriler bu yıldızı verir."""
    with get_engine().begin() as connection:
        connection.execute(update(Order).where(Order.status == "open").values(stars=stars))


def play_all_days(game, serve_count):
    for _ in range(5):
        game.start_day()
        for index in range(serve_count):
            order = game.state()["day"]["orders"][index]
            game.wait_for(order)
            assert game.serve(order).status_code == 200
        set_open_stars(4)  # düşük puandan iflas etmesin
        game.finish_day()


def test_game_finishes_after_five_days(game):
    play_all_days(game, serve_count=0)

    assert game.state()["game_finished"] is True
    assert_error(game.post("/days"), 409, "GAME_FINISHED")


def test_leaderboard_orders_finished_games_by_earnings(stocked, client, clock):
    play_all_days(stocked, serve_count=4)
    poor = Game(client, clock, "Kazanmayan")
    play_all_days(poor, serve_count=0)
    Game(client, clock, "Bitirmeyen").start_day()

    rows = client.get("/api/leaderboard").json()

    names = [row["nickname"] for row in rows]
    earnings = [row["total_earned"] for row in rows]
    assert earnings == sorted(earnings, reverse=True)
    assert earnings[0] == stocked.state()["total_earned"] > 0
    assert "Kazanmayan" in names
    assert "Bitirmeyen" not in names
    assert [row["rank"] for row in rows] == list(range(1, len(rows) + 1))


def test_database_failure_returns_readable_error(client):
    def broken():
        raise OperationalError("SELECT 1", {}, Exception("kapalı"))

    app.dependency_overrides[get_session] = broken

    assert_error(client.get("/api/leaderboard"), 503, "DATABASE_UNAVAILABLE")


def test_catalog_lists_prices(client):
    catalog = client.get("/api/catalog").json()

    assert catalog["capacity"] == {"small": 3, "medium": 5, "large": 7}
    assert len(catalog["ingredient_prices"]) == 10
    assert catalog["special_customers"]["3"] == ["hasty", "gourmet"]


def open_orders(game):
    return [order for order in game.state()["day"]["orders"] if order["status"] == "open"]


def test_endless_needs_no_stock_or_shop(endless):
    state = endless.state()
    assert (state["mode"], state["money"], state["stock"]) == ("endless", 0, {})
    assert state["upgrades"] == ["second_machine"]
    purchase = {"ingredient": "kiwi", "quantity": 1}
    assert_error(endless.post("/stock/purchases", purchase), 409, "NO_SHOP")
    assert_error(endless.post("/upgrades", {"upgrade": "fast_machine"}), 409, "NO_SHOP")

    order = endless.start_day()[0]
    endless.wait_for(order)
    result = endless.serve(order).json()

    assert result["accepted"]
    assert endless.state()["total_earned"] == result["payment"] + result["tip"] > 0


def test_endless_continues_while_customers_are_served(endless):
    endless.start_day()
    for _ in range(40):
        order = open_orders(endless)[0]
        endless.wait_for(order)
        assert endless.serve(order).json()["accepted"]
        orders = open_orders(endless)
        assert len(orders) >= 6
        assert not endless.state()["day"]["is_over"]
        for arriving in orders:
            present = [o for o in orders if o["arrives_at"] <= arriving["arrives_at"]]
            present = [o for o in present if o["expires_at"] > arriving["arrives_at"]]
            assert len(present) <= 3
    assert_error(endless.post("/days"), 409, "DAY_IN_PROGRESS")


def test_endless_next_customer_comes_soon_after_serving(endless):
    order = endless.start_day()[0]
    endless.wait_for(order)
    endless.serve(order)

    following = open_orders(endless)[0]
    wait = datetime.fromisoformat(following["arrives_at"]) - endless.clock.now
    assert wait.total_seconds() <= 8


def test_endless_ends_after_three_missed_customers(endless, client):
    orders = endless.start_day()
    expiries = sorted(datetime.fromisoformat(order["expires_at"]) for order in orders)

    endless.clock.now = expiries[1]
    assert endless.state()["day"]["is_over"] is False
    endless.clock.now = expiries[2]
    state = endless.state()
    assert state["day"]["is_over"]
    assert state["game_finished"]

    waiting = next(
        order
        for order in orders
        if datetime.fromisoformat(order["arrives_at"])
        <= expiries[2]
        < datetime.fromisoformat(order["expires_at"])
    )
    assert_error(endless.serve(waiting), 409, "GAME_FINISHED")
    assert_error(endless.post("/days"), 409, "GAME_FINISHED")


def test_rejected_bucket_costs_a_life(endless):
    endless.start_day()
    for lives_left in (2, 1, 0):
        order = open_orders(endless)[0]
        endless.wait_for(order)
        assert endless.serve(order, ingredients=[]).json()["accepted"] is False
        assert endless.state()["day"]["is_over"] is (lives_left == 0)


def test_leaderboards_are_separate(client, clock):
    runner = Game(client, clock, "Sonsuzcu", mode="endless")
    order = runner.start_day()[0]
    runner.wait_for(order)
    runner.serve(order)

    def names(mode):
        return [row["nickname"] for row in client.get(f"/api/leaderboard?mode={mode}").json()]

    assert "Sonsuzcu" not in names("endless")
    clock.advance(600)
    assert "Sonsuzcu" in names("endless")
    assert "Sonsuzcu" not in names("classic")
    assert_error(client.get("/api/leaderboard?mode=yok"), 422, "INVALID_REQUEST")


def set_all_stars(stars):
    """Oyuncunun kayıtlı siparişlerini istenen yıldıza getirir."""
    with get_engine().begin() as connection:
        connection.execute(update(Order).values(stars=stars))


def test_rating_changes_only_after_the_day(stocked):
    assert (stocked.state()["rating"], stocked.state()["next_customers"]) == (3.0, 5)
    order = stocked.start_day()[0]
    stocked.wait_for(order)

    assert stocked.serve(order).json()["stars"] == 5
    assert stocked.state()["rating"] == 3.0

    stocked.finish_day()
    state = stocked.state()
    # 5 başlangıç yorumu, 5 yıldızlı bir servis ve kaçan 4 müşteri: (15 + 5 + 4) / 10
    assert (state["day"]["opening_rating"], state["rating"]) == (3.0, 2.4)
    assert [item["stars"] for item in state["day"]["orders"]].count(1) == 4
    assert state["next_customers"] == 5
    assert len(stocked.start_day()) == 5


def test_good_rating_brings_customers_and_money(stocked):
    stocked.start_day()
    stocked.finish_day()
    set_all_stars(5)
    assert (stocked.state()["rating"], stocked.state()["next_customers"]) == (4.0, 7)

    orders = stocked.start_day()
    assert len(orders) == 7
    stocked.wait_for(orders[0])
    price = {"small": 30, "medium": 50, "large": 70}[orders[0]["bucket_size"]]
    assert stocked.serve(orders[0]).json()["payment"] == round(price * 1.1)


def test_endless_rating_changes_with_every_customer(endless):
    endless.start_day()
    order = open_orders(endless)[0]
    endless.wait_for(order)
    endless.serve(order)
    state = endless.state()
    assert (state["rating"], state["next_customers"]) == (3.3, None)

    endless.clock.advance(600)
    # Kaçan üç müşteri sayılır, oyun bittikten sonra süresi dolanlar sayılmaz: (20 + 3) / 9
    assert endless.state()["rating"] == 2.6


def test_leaderboard_shows_rating(client, clock):
    runner = Game(client, clock, "Puanlı", mode="endless")
    runner.start_day()
    clock.advance(600)

    def rating():
        rows = client.get("/api/leaderboard?mode=endless").json()
        return next(row["rating"] for row in rows if row["nickname"] == "Puanlı")

    assert rating() == 2.2
    set_all_stars(None)  # Puan sisteminden önceki oyunlar
    assert rating() is None


def set_resources(money, **stock):
    with get_engine().begin() as connection:
        connection.execute(update(Player).values(money=money))
        connection.execute(update(Stock).values(quantity=0))
        for item, quantity in stock.items():
            connection.execute(
                update(Stock).where(Stock.ingredient == item).values(quantity=quantity)
            )


def test_two_low_rated_days_bankrupt_the_cafe(stocked, client):
    stocked.start_day()
    assert stocked.state()["rating_warning"] is False
    stocked.finish_day()
    state = stocked.state()
    assert (state["bankrupt"], state["rating_warning"]) == (None, True)

    stocked.start_day()
    assert stocked.state()["bankrupt"] is None
    stocked.finish_day()
    state = stocked.state()
    assert (state["bankrupt"], state["rating_warning"]) == ("rating", False)
    assert state["game_finished"]
    assert_error(stocked.post("/days"), 409, "BANKRUPT")
    purchase = {"ingredient": "kiwi", "quantity": 1}
    assert_error(stocked.post("/stock/purchases", purchase), 409, "BANKRUPT")
    assert_error(stocked.post("/upgrades", {"upgrade": "patient_customers"}), 409, "BANKRUPT")


def test_rating_of_exactly_three_counts_as_low(stocked):
    for expected in (None, "rating"):
        stocked.start_day()
        set_all_stars(3)
        stocked.finish_day()
        assert (stocked.state()["rating"], stocked.state()["bankrupt"]) == (3.0, expected)


def test_good_day_resets_the_low_rating_count(stocked):
    stocked.start_day()
    stocked.finish_day()
    assert stocked.state()["rating_warning"]

    stocked.start_day()
    set_all_stars(4)
    stocked.finish_day()
    assert (stocked.state()["rating"], stocked.state()["rating_warning"]) == (3.7, False)

    stocked.start_day()
    stocked.finish_day()
    state = stocked.state()
    assert state["rating"] <= 3
    assert (state["bankrupt"], state["rating_warning"]) == (None, True)


def test_days_before_ratings_do_not_bankrupt(stocked):
    stocked.start_day()
    stocked.finish_day()
    set_all_stars(None)
    assert stocked.state()["rating_warning"] is False
    stocked.start_day()
    stocked.finish_day()
    state = stocked.state()
    assert (state["bankrupt"], state["rating_warning"]) == (None, True)


def test_last_day_never_bankrupts(stocked, client):
    for day in range(1, 6):
        stocked.start_day()
        if day < 5:
            set_all_stars(5)
        else:
            set_all_stars(1)
            set_resources(0)
        stocked.finish_day()
    state = stocked.state()
    assert state["rating"] < 3
    assert (state["game_finished"], state["bankrupt"]) == (True, None)
    assert "Ege" in [row["nickname"] for row in client.get("/api/leaderboard").json()]


def test_no_money_and_no_stock_bankrupts_between_days(stocked):
    stocked.start_day()
    set_open_stars(5)
    stocked.finish_day()
    set_resources(1)
    assert stocked.state()["bankrupt"] == "money"
    set_resources(2)  # en ucuz malzeme 2 lira
    assert stocked.state()["bankrupt"] is None
    set_resources(0, kiwi=1)
    assert stocked.state()["bankrupt"] is None


def test_day_closes_at_once_when_nobody_can_be_served(stocked, clock):
    set_resources(0)
    order = stocked.start_day()[0]
    state = stocked.state()
    assert state["day"]["is_over"]
    assert (state["bankrupt"], state["rating"]) == ("money", 2.0)
    assert state["day"]["ends_at"] == state["server_time"]
    stocked.wait_for(order)
    assert_error(stocked.serve(order), 409, "BANKRUPT")
    clock.advance(600)
    assert (stocked.state()["bankrupt"], stocked.state()["rating"]) == ("money", 2.0)


def test_serving_a_customer_saves_a_broke_player(stocked):
    set_resources(0)
    with get_engine().begin() as connection:
        connection.execute(update(Stock).values(quantity=5))
    order = stocked.start_day()[0]
    assert stocked.state()["day"]["is_over"] is False
    stocked.wait_for(order)
    assert stocked.serve(order).json()["accepted"]
    state = stocked.state()
    assert (state["day"]["is_over"], state["bankrupt"]) == (False, None)


def test_refused_bucket_can_bankrupt_a_broke_player(stocked):
    order = stocked.start_day()[0]
    set_resources(0, kiwi=1)
    stocked.wait_for(order)
    wrong = ["kiwi"]
    if len(order["ingredients"]) == 2 and "kiwi" in order["ingredients"]:
        wrong = []
        set_resources(0)
    assert stocked.serve(order, ingredients=wrong).json()["accepted"] is False
    assert stocked.state()["bankrupt"] == "money"


def test_bankrupt_game_is_not_on_the_leaderboard(client, clock):
    runner = Game(client, clock, "Batan")
    for _ in range(2):
        runner.start_day()
        runner.finish_day()
    assert runner.state()["bankrupt"] == "rating"
    assert "Batan" not in [row["nickname"] for row in client.get("/api/leaderboard").json()]
