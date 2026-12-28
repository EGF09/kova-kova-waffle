from random import Random

import pytest

from src.game import rules
from src.game.catalog import CAPACITY, ENDLESS_LIVES, SAUCES, Bucket, Customer, Upgrade

LAYERS = ("milk_chocolate", "banana", "hazelnut")


@pytest.mark.parametrize(
    "bucket,limit,price", [(Bucket.SMALL, 3, 30), (Bucket.MEDIUM, 5, 50), (Bucket.LARGE, 7, 70)]
)
def test_full_bucket_and_overflow(bucket, limit, price):
    full = ["banana"] * limit
    rules.check_capacity(bucket, full)
    assert rules.evaluate(bucket, full, bucket, full, 1).payment == price
    with pytest.raises(rules.RuleError) as error:
        rules.check_capacity(bucket, full + ["banana"])
    assert error.value.code == "BUCKET_OVERFLOW"


@pytest.mark.parametrize(
    "upgrades,start,end", [([], 4000, 7000), ([Upgrade.FAST_MACHINE], 2000, 5000)]
)
def test_bake_limits(upgrades, start, end):
    rules.check_waffle(start, upgrades)
    rules.check_waffle(end, upgrades)
    for duration, code in [(start - 1, "WAFFLE_RAW"), (end + 1, "WAFFLE_BURNT")]:
        with pytest.raises(rules.RuleError) as error:
            rules.check_waffle(duration, upgrades)
        assert error.value.code == code


@pytest.mark.parametrize(
    "given,bucket,mistakes,tip",
    [
        (LAYERS[::-1], Bucket.SMALL, 0, 9),
        (LAYERS[:2], Bucket.SMALL, 1, 4),
        ((*LAYERS[:2], "kiwi"), Bucket.SMALL, 1, 4),
        ((*LAYERS[:2], "banana"), Bucket.SMALL, 1, 4),
        (LAYERS, Bucket.MEDIUM, 1, 4),
        (LAYERS[:1], Bucket.SMALL, 2, 0),
    ],
)
def test_match_and_tip(given, bucket, mistakes, tip):
    result = rules.evaluate(Bucket.SMALL, LAYERS, bucket, given, 1)
    accepted = mistakes < 2
    payment = {0: 30, 1: 20}.get(mistakes, 0)
    assert result == rules.ServeResult(
        accepted, mistakes, payment, tip, 5 - mistakes if accepted else 1
    )


def test_half_missing_is_accepted_for_half_price():
    wanted = (*LAYERS, "kiwi")
    assert rules.evaluate(Bucket.MEDIUM, wanted, Bucket.MEDIUM, LAYERS[:2], 1) == rules.ServeResult(
        True, 2, 25, 0, 3
    )


@pytest.mark.parametrize(
    "elapsed,expected",
    [
        (-1, "ORDER_NOT_ARRIVED"),
        (0, None),
        (9999, None),
        (10000, "ORDER_EXPIRED"),
        (10001, "ORDER_EXPIRED"),
    ],
)
def test_patience(elapsed, expected):
    assert rules.timing_error(elapsed, 10000) == expected


@pytest.mark.parametrize("quantity,expected", [(0, False), (1, False), (2, True), (3, True)])
def test_repeated_ingredient(quantity, expected):
    stock = {"banana": quantity}
    assert rules.has_stock(stock, {"banana": 2}) is expected
    assert stock == {"banana": quantity}


def test_tip_decreases_with_time():
    assert rules.evaluate(Bucket.SMALL, LAYERS, Bucket.SMALL, LAYERS, 0.5).tip == 4


@pytest.mark.parametrize("day", range(1, 6))
def test_generated_orders(day):
    orders = rules.generate_orders(day, [], Random(42))
    assert len(orders) == 4 + day
    for order in orders:
        assert len(order.ingredients) <= CAPACITY[order.bucket_size]
        assert len(set(order.ingredients).intersection(SAUCES)) == 1
        patience = (48 - 5 * day) * (0.7 if order.customer_type == Customer.HASTY else 1)
        assert order.expires_after - order.arrives_after == pytest.approx(patience)


@pytest.mark.parametrize(
    "day,hasty,gourmet", [(1, 0, 0), (2, 1, 0), (3, 1, 1), (4, 2, 1), (5, 2, 2)]
)
def test_special_customers_of_the_day(day, hasty, gourmet):
    for seed in range(20):
        types = [order.customer_type for order in rules.generate_orders(day, [], Random(seed))]
        assert (types.count(Customer.HASTY), types.count(Customer.GOURMET)) == (hasty, gourmet)


@pytest.mark.parametrize("day", range(1, 6))
@pytest.mark.parametrize("upgrades", [[], [Upgrade.PATIENT_CUSTOMERS]])
def test_at_most_three_customers_wait(day, upgrades):
    """Acelecinin erken ayrılması dördüncü müşteriye yer açmamalı."""
    for seed in range(200):
        orders = rules.generate_orders(day, upgrades, Random(seed))
        for order in orders:
            waiting = [
                other
                for other in orders
                if other.arrives_after <= order.arrives_after < other.expires_after
            ]
            assert len(waiting) <= 3


def test_special_recipes():
    orders = [order for seed in range(20) for order in rules.plan_endless(5, [], Random(seed))]
    for order in orders:
        assert len(set(order.ingredients)) == len(order.ingredients) <= CAPACITY[order.bucket_size]
        if order.customer_type == Customer.HASTY:
            assert order.bucket_size == Bucket.SMALL
        if order.customer_type == Customer.GOURMET:
            assert order.bucket_size == Bucket.LARGE
            assert {"dark_chocolate", "pistachio"} <= set(order.ingredients)


@pytest.mark.parametrize(
    "customer,given,payment,tip",
    [
        (Customer.NORMAL, LAYERS, 30, 9),
        (Customer.HASTY, LAYERS, 30, 18),
        (Customer.HASTY, LAYERS[:2], 20, 9),
        (Customer.GOURMET, LAYERS, 30, 18),
        (Customer.GOURMET, LAYERS[:2], 20, 0),
    ],
)
def test_tip_depends_on_customer(customer, given, payment, tip):
    result = rules.evaluate(Bucket.SMALL, LAYERS, Bucket.SMALL, given, 1, customer)
    assert (result.accepted, result.payment, result.tip) == (True, payment, tip)


def test_patient_customers():
    first = rules.generate_orders(1, [Upgrade.PATIENT_CUSTOMERS], Random(1))[0]
    assert first.expires_after - first.arrives_after == 64.5


def test_payment_drops_with_each_missing_ingredient():
    wanted = [*LAYERS, "strawberry", "kiwi", "blueberry", "pistachio"]
    payments = [
        rules.evaluate(Bucket.LARGE, wanted, Bucket.LARGE, wanted[: 7 - missing], 1).payment
        for missing in range(4)
    ]
    assert payments == [70, 60, 50, 40]


@pytest.mark.parametrize("waiting,arrival", [([], 2), ([20], 6)])
def test_next_customer_comes_early_after_someone_leaves(waiting, arrival):
    assert rules.pull_forward(1, waiting, [(30, 73)]) == [(arrival, arrival + 43)]


def test_pull_forward_never_delays_a_customer():
    assert rules.pull_forward(1, [20], [(1, 44)]) == [(1, 44)]


def test_pull_forward_keeps_at_most_three_waiting():
    moved = rules.pull_forward(1, [20, 30], [(40, 83), (50, 93), (60, 103)])
    # Üçüncü yer dolunca sonraki müşteriler 20. ve 30. saniyede boşalan yeri bekler.
    assert [arrival for arrival, _ in moved] == [6, 20, 30]


def test_customers_come_faster_on_later_days():
    gaps = [rules.arrival_gap(day) for day in range(1, 6)]
    assert gaps == sorted(gaps, reverse=True)
    assert gaps[-1] > 0


@pytest.mark.parametrize(
    "served,patience", [(0, 45), (4, 45), (5, 43), (60, 21), (65, 20), (500, 20)]
)
def test_endless_patience_shrinks_to_a_limit(served, patience):
    assert rules.endless_patience(served) == patience


def test_endless_starts_with_normal_customers():
    orders = rules.plan_endless(4, [], Random(3))
    assert {order.customer_type for order in orders} == {Customer.NORMAL}
    later = [rules.plan_endless(5, [], Random(seed)) for seed in range(20)]
    assert {order.customer_type for plan in later for order in plan} == set(Customer)


def test_endless_plan_outlasts_lives():
    assert len(rules.plan_endless(0, [], Random(1))) > ENDLESS_LIVES


@pytest.mark.parametrize("waiting", [[], [30.0], [12.0, 44.0], [5.0, 20.0, 40.0]])
def test_endless_plan_respects_waiting_customers(waiting):
    for seed in range(200):
        orders = rules.plan_endless(30, waiting, Random(seed))
        for order in orders:
            at = order.arrives_after
            count = sum(leaves > at for leaves in waiting)
            count += sum(o.arrives_after <= at < o.expires_after for o in orders)
            assert count <= 3


@pytest.mark.parametrize(
    "mistakes,patience_left,stars",
    [
        (0, 1, 5),
        (0, 0.5, 5),
        (0, 0.49, 4),
        (0, 0.2, 4),
        (0, 0.19, 3),
        (1, 1, 4),
        (2, 0.1, 2),
        (3, 0.1, 2),
    ],
)
def test_stars_depend_on_accuracy_and_speed(mistakes, patience_left, stars):
    assert rules.customer_stars(mistakes, patience_left) == stars


def test_refused_bucket_gets_one_star():
    assert rules.evaluate(Bucket.SMALL, LAYERS, Bucket.SMALL, [], 1).stars == 1


@pytest.mark.parametrize("stars,reviews,rating", [(0, 0, 3), (25, 5, 4), (5, 5, 2), (5, 1, 3.3)])
def test_rating_is_an_average_with_starting_reviews(stars, reviews, rating):
    assert rules.restaurant_rating(stars, reviews) == rating


@pytest.mark.parametrize(
    "rating,count", [(1, 6), (2.4, 6), (2.5, 7), (3, 7), (3.4, 7), (3.5, 8), (4.4, 8), (4.5, 9)]
)
def test_rating_changes_customer_count(rating, count):
    assert rules.customer_count(3, rating) == count
    assert len(rules.generate_orders(3, [], Random(1), rating)) == count


@pytest.mark.parametrize("rating,payment", [(1, 24), (3, 30), (5, 36)])
def test_rating_changes_payment_but_not_tip(rating, payment):
    result = rules.evaluate(Bucket.SMALL, LAYERS, Bucket.SMALL, LAYERS, 1, rating=rating)
    assert (result.payment, result.tip) == (payment, 9)


def test_bucket_can_be_served_with_half_of_the_ingredients():
    wanted = ("milk_chocolate", "kiwi", "banana", "hazelnut")
    assert rules.can_serve({"kiwi": 1, "banana": 5}, wanted)
    assert not rules.can_serve({"kiwi": 9}, wanted)


KIWI = ("milk_chocolate", "kiwi")
NUTS = ("dark_chocolate", "hazelnut")


@pytest.mark.parametrize(
    "stock,waiting,seconds",
    [
        ({"kiwi": 0}, [(KIWI, 30)], 0),  # malzeme yok
        ({"kiwi": 1}, [(NUTS, 30)], 0),  # malzeme var ama kimseye yaramaz
        ({"kiwi": 1}, [(KIWI, 20), (NUTS, 30)], 20),  # son umut 20 saniye sonra gider
        ({"kiwi": 1}, [(NUTS, 20), (KIWI, 30)], None),  # sona kalan servis edilebilir
        ({"kiwi": 1}, [], None),  # kalan malzeme yarına yarayabilir
    ],
)
def test_broke_player_closes_when_the_last_chance_leaves(stock, waiting, seconds):
    assert rules.broke_after(stock, waiting) == seconds
