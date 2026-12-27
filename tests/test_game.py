from random import Random

import pytest

from src.game.rules import (
    CAPACITY,
    FRUITS,
    INGREDIENTS,
    SAUCES,
    TOPPINGS,
    Bucket,
    Sale,
    ServiceError,
    generate_order,
    serve,
)

LAYERS = ("milk_chocolate", "banana", "hazelnut")
ORDER = Bucket("small", LAYERS)


def attempt(order=ORDER, prepared=ORDER, **changes):
    params = dict(
        stock=dict.fromkeys(INGREDIENTS, 10), elapsed_ms=7000, patience_ms=10000, baked_ms=5000
    )
    return serve(order, prepared, **(params | changes))


@pytest.mark.parametrize(
    "size,limit,price", [("small", 3, 30), ("medium", 5, 50), ("large", 7, 70)]
)
def test_full_bucket_and_overflow(size, limit, price):
    full = Bucket(size, INGREDIENTS[:limit])
    assert attempt(full, full) == Sale(True, price, 10)
    with pytest.raises(ServiceError, match="BUCKET_OVERFLOW"):
        attempt(full, Bucket(size, INGREDIENTS[: limit + 1]))


@pytest.mark.parametrize(
    "changes,code",
    [
        ({"elapsed_ms": -1}, "ORDER_NOT_ARRIVED"),
        ({"elapsed_ms": 10000}, "ORDER_EXPIRED"),
        ({"baked_ms": -1}, "INVALID_BAKE_TIME"),
        ({"baked_ms": 7001}, "INVALID_BAKE_TIME"),
        ({"baked_ms": 3999}, "WAFFLE_RAW"),
        ({"baked_ms": 6001}, "WAFFLE_BURNT"),
        ({"baked_ms": 2999, "fast_machine": True}, "WAFFLE_RAW"),
        ({"baked_ms": 5001, "fast_machine": True}, "WAFFLE_BURNT"),
        ({"stock": {}}, "OUT_OF_STOCK"),
    ],
)
def test_service_errors(changes, code):
    with pytest.raises(ServiceError) as error:
        attempt(**changes)
    assert error.value.code == code


@pytest.mark.parametrize("fast,baked", [(False, 4000), (False, 6000), (True, 3000), (True, 5000)])
def test_inclusive_bake_limits_before_expiry(fast, baked):
    assert attempt(fast_machine=fast, baked_ms=baked, elapsed_ms=9999).earnings == 40


def test_repeated_ingredient_requires_two_units_without_mutating_stock():
    double = Bucket("small", ("banana", "banana"))
    stock = {"banana": 1}
    with pytest.raises(ServiceError, match="OUT_OF_STOCK"):
        attempt(double, double, stock=stock)
    stock["banana"] = 2
    assert attempt(double, double, stock=stock).accepted
    assert stock == {"banana": 2}


@pytest.mark.parametrize(
    "prepared,expected",
    [
        (Bucket("small", LAYERS[::-1]), Sale(True, 30, 10)),
        (Bucket("small", LAYERS[:2]), Sale(True, 30, 5)),
        (Bucket("small", (*LAYERS[:2], "kiwi")), Sale(True, 30, 5)),
        (Bucket("small", LAYERS[:1]), Sale(False, 0, 0)),
        (Bucket("medium", LAYERS), Sale(False, 0, 0)),
    ],
)
def test_match_and_tip(prepared, expected):
    assert attempt(prepared=prepared) == expected


def test_generated_orders_are_playable():
    rng = Random(42)
    orders = [generate_order(rng) for _ in range(100)]
    assert {order.bucket_size for order in orders} == set(CAPACITY)
    for order in orders:
        assert all(
            set(group).intersection(order.ingredients) for group in (SAUCES, FRUITS, TOPPINGS)
        )
        assert attempt(order, order).accepted


@pytest.mark.parametrize("size,items", [("unknown", LAYERS), ("small", ("unknown",))])
def test_unknown_codes(size, items):
    with pytest.raises(ValueError):
        Bucket(size, items)
