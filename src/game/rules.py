"""Sipariş üretme, pişme, kapasite ve kazanç kuralları."""

from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from random import Random

from src.game.catalog import (
    BUCKET_NAMES,
    BUCKET_PRICES,
    CAPACITY,
    PATIENCE_FACTORS,
    SAUCES,
    SPECIAL_CUSTOMERS,
    TIP_FACTORS,
    Bucket,
    Customer,
    Ingredient,
    Upgrade,
)

MAX_WAITING_CUSTOMERS = 3
MAX_TIP_RATE = 0.3
NEXT_CUSTOMER_DELAY = 2.0  # bekleyen kalmayınca sıradaki müşterinin geliş süresi, saniye
ENDLESS_PLAN_SIZE = 6  # can sayısından fazla olmalı, yoksa oyun bitmeden müşteri tükenir


class RuleError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class PlannedOrder:
    customer_type: Customer
    bucket_size: Bucket
    ingredients: list[Ingredient]
    arrives_after: float  # gün başından itibaren saniye
    expires_after: float


@dataclass(frozen=True)
class ServeResult:
    accepted: bool
    mistakes: int
    payment: int
    tip: int


def arrival_gap(day_number: int) -> float:
    """İki müşteri arasındaki en kısa süre. Günler ilerledikçe kısalır."""
    return 7.0 - day_number


def _plan_recipe(customer: Customer, rng: Random) -> tuple[Bucket, list[Ingredient]]:
    bucket = {Customer.HASTY: Bucket.SMALL, Customer.GOURMET: Bucket.LARGE}.get(customer)
    bucket = bucket or rng.choice(list(Bucket))
    size = rng.randint(CAPACITY[bucket] - 1, CAPACITY[bucket])
    if customer == Customer.GOURMET:
        fixed = [Ingredient.DARK_CHOCOLATE, Ingredient.PISTACHIO]
    else:
        fixed = [rng.choice(SAUCES)]
    extras = [item for item in Ingredient if item not in SAUCES and item not in fixed]
    return bucket, fixed + rng.sample(extras, size - len(fixed))


def _plan_customers(day_number: int, rng: Random) -> list[Customer]:
    """Özel müşterileri günün rastgele sıralarına yerleştirir."""
    customers = [Customer.NORMAL] * (4 + day_number)
    specials = SPECIAL_CUSTOMERS.get(day_number, [])
    for index, customer in zip(
        rng.sample(range(len(customers)), len(specials)), specials, strict=True
    ):
        customers[index] = customer
    return customers


def generate_orders(day_number: int, upgrades: Collection[str], rng: Random) -> list[PlannedOrder]:
    """Günler ilerledikçe müşteri sayısı artar, sabır azalır, özel müşteriler çoğalır."""
    patience = 48 - 5 * day_number
    if Upgrade.PATIENT_CUSTOMERS in upgrades:
        patience *= 1.5

    gap = arrival_gap(day_number)
    return _schedule(_plan_customers(day_number, rng), patience, 2.0, (gap, gap + 6), [], rng)


def endless_patience(served: int) -> int:
    """Sonsuz modda her 5 servis sabrı 2 saniye kısaltır, 20 saniyenin altına inmez."""
    return max(20, 45 - served // 5 * 2)


def plan_endless(served: int, waiting: Sequence[float], rng: Random) -> list[PlannedOrder]:
    """Sonsuz modun sıradaki müşterileri.

    waiting, tezgâhtaki müşterilerin kaç saniye sonra ayrılacağıdır.
    """
    customers = [Customer.NORMAL] * ENDLESS_PLAN_SIZE
    if served >= 5:
        customers = rng.choices(list(Customer), weights=[60, 25, 15], k=ENDLESS_PLAN_SIZE)
    first = rng.uniform(4, 8) if waiting else 2.0
    return _schedule(customers, endless_patience(served), first, (5, 10), waiting, rng)


def _schedule(
    customers: Sequence[Customer],
    patience: float,
    arrival: float,
    gap: tuple[float, float],
    waiting: Sequence[float],
    rng: Random,
) -> list[PlannedOrder]:
    orders: list[PlannedOrder] = []
    departures = list(waiting)
    for customer in customers:
        if len(departures) >= MAX_WAITING_CUSTOMERS:
            # Sabırlar farklı olduğundan geliş sırasına değil, ayrılma zamanına bakılır.
            arrival = max(arrival, sorted(departures)[-MAX_WAITING_CUSTOMERS])
        bucket, ingredients = _plan_recipe(customer, rng)
        expires = arrival + patience * PATIENCE_FACTORS[customer]
        orders.append(PlannedOrder(customer, bucket, ingredients, arrival, expires))
        departures.append(expires)
        arrival += rng.uniform(*gap)
    return orders


def pull_forward(
    day_number: int, waiting: Sequence[float], upcoming: Sequence[tuple[float, float]]
) -> list[tuple[float, float]]:
    """Bir müşteri ayrılınca sıradakileri öne çeker, hiçbirini geciktirmez.

    waiting: bekleyenlerin sabrının bitmesine kalan süreler.
    upcoming: gelecek müşterilerin (geliş, bitiş) süreleri. Hepsi şu andan itibaren saniyedir.
    """
    gap = arrival_gap(day_number)
    earliest = gap if waiting else NEXT_CUSTOMER_DELAY
    leaving = sorted(waiting)
    moved: list[tuple[float, float]] = []
    for arrives, expires in upcoming:
        if len(leaving) >= MAX_WAITING_CUSTOMERS:
            earliest = max(earliest, leaving[-MAX_WAITING_CUSTOMERS])
        arrival = min(arrives, earliest)
        moved.append((arrival, arrival + expires - arrives))
        leaving = sorted([*leaving, moved[-1][1]])
        earliest = arrival + gap
    return moved


def bake_range_ms(upgrades: Collection[str]) -> tuple[int, int]:
    """Waffle'ın ne çiğ ne yanık olduğu süre aralığı."""
    return (2000, 5000) if Upgrade.FAST_MACHINE in upgrades else (4000, 7000)


def check_waffle(baked_ms: int, upgrades: Collection[str]) -> None:
    ready, burnt = bake_range_ms(upgrades)
    if baked_ms < ready:
        raise RuleError("WAFFLE_RAW", "Waffle henüz çiğ.")
    if baked_ms > burnt:
        raise RuleError("WAFFLE_BURNT", "Waffle yandı, yenisini pişirin.")


def check_capacity(bucket: Bucket, ingredients: Sequence[str]) -> None:
    if len(ingredients) > CAPACITY[bucket]:
        raise RuleError(
            "BUCKET_OVERFLOW",
            f"{BUCKET_NAMES[bucket]} kova en fazla {CAPACITY[bucket]} malzeme alır.",
        )


def timing_error(elapsed: float, patience: float) -> str | None:
    """Gelişten beri geçen süre ve toplam sabır saniye cinsindendir."""
    if elapsed < 0:
        return "ORDER_NOT_ARRIVED"
    if elapsed >= patience:
        return "ORDER_EXPIRED"
    return None


def has_stock(stock: Mapping[str, int], used: Mapping[str, int]) -> bool:
    return all(stock.get(item, 0) >= count for item, count in used.items())


def evaluate(
    wanted_bucket: Bucket,
    wanted: Sequence[str],
    bucket: Bucket,
    given: Sequence[str],
    patience_left: float,
    customer: Customer = Customer.NORMAL,
) -> ServeResult:
    """patience_left, müşterinin kalan sabrının 0 ile 1 arasındaki oranıdır."""
    missing = (Counter(wanted) - Counter(given)).total()
    extra = (Counter(given) - Counter(wanted)).total()
    mistakes = max(missing, extra) + (bucket != wanted_bucket)
    if mistakes * 2 > len(wanted):
        return ServeResult(False, mistakes, 0, 0)

    price = BUCKET_PRICES[wanted_bucket]
    payment = round(price * (1 - mistakes / len(wanted)))
    tip_share = max(0, 2 - mistakes) / 2
    if customer == Customer.GOURMET and mistakes:
        tip_share = 0  # Gurme tek hatada bahşiş bırakmaz.
    tip = price * MAX_TIP_RATE * TIP_FACTORS[customer] * patience_left * tip_share
    return ServeResult(True, mistakes, payment, round(tip))
