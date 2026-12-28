"""Sipariş üretme, pişme, kapasite ve kazanç kuralları."""

from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from random import Random

from src.game.catalog import (
    BUCKET_NAMES,
    BUCKET_PRICES,
    CAPACITY,
    SAUCES,
    Bucket,
    Ingredient,
    Upgrade,
)

MAX_WAITING_CUSTOMERS = 3
MAX_TIP_RATE = 0.3
NEXT_CUSTOMER_DELAY = 2.0  # bekleyen kalmayınca sıradaki müşterinin geliş süresi, saniye


class RuleError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class PlannedOrder:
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


def generate_orders(day_number: int, upgrades: Collection[str], rng: Random) -> list[PlannedOrder]:
    """Günler ilerledikçe müşteri sayısı artar, sabır azalır."""
    patience = 48 - 5 * day_number
    if Upgrade.PATIENT_CUSTOMERS in upgrades:
        patience *= 1.5
    extras = [item for item in Ingredient if item not in SAUCES]

    gap = arrival_gap(day_number)
    orders: list[PlannedOrder] = []
    arrival = 2.0
    for index in range(4 + day_number):
        if index >= MAX_WAITING_CUSTOMERS:
            arrival = max(arrival, orders[index - MAX_WAITING_CUSTOMERS].expires_after)
        bucket = rng.choice(list(Bucket))
        size = rng.randint(CAPACITY[bucket] - 1, CAPACITY[bucket])
        ingredients = [rng.choice(SAUCES), *rng.sample(extras, size - 1)]
        orders.append(PlannedOrder(bucket, ingredients, arrival, arrival + patience))
        arrival += rng.uniform(gap, gap + 6)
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
    return ServeResult(
        True, mistakes, payment, round(price * MAX_TIP_RATE * patience_left * tip_share)
    )
