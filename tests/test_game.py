from random import Random

import pytest

from src.game import rules
from src.game.catalog import CAPACITY, SAUCES, Bucket, Upgrade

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
    assert result == rules.ServeResult(accepted, mistakes, payment, tip)


def test_half_missing_is_accepted_for_half_price():
    wanted = (*LAYERS, "kiwi")
    assert rules.evaluate(Bucket.MEDIUM, wanted, Bucket.MEDIUM, LAYERS[:2], 1) == rules.ServeResult(
        True, 2, 25, 0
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
    for index, order in enumerate(orders):
        assert len(order.ingredients) <= CAPACITY[order.bucket_size]
        assert len(set(order.ingredients).intersection(SAUCES)) == 1
        assert order.expires_after - order.arrives_after == pytest.approx(48 - 5 * day)
        if index >= 3:
            assert order.arrives_after >= orders[index - 3].expires_after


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
