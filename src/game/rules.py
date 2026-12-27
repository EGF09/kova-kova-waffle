from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from random import Random

CAPACITY = {"small": 3, "medium": 5, "large": 7}
PRICES = {"small": 30, "medium": 50, "large": 70}
SAUCES = ("milk_chocolate", "white_chocolate", "dark_chocolate")
FRUITS = ("strawberry", "banana", "kiwi", "blueberry")
TOPPINGS = ("pistachio", "hazelnut", "sprinkles")
INGREDIENTS = SAUCES + FRUITS + TOPPINGS


@dataclass(frozen=True)
class Bucket:
    bucket_size: str
    ingredients: tuple[str, ...]

    def __post_init__(self):
        if self.bucket_size not in CAPACITY or not set(self.ingredients).issubset(INGREDIENTS):
            raise ValueError("Geçersiz kova boyu veya malzeme")


@dataclass(frozen=True)
class Sale:
    accepted: bool
    payment: int
    tip: int

    @property
    def earnings(self) -> int:
        return self.payment + self.tip


class ServiceError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def generate_order(rng: Random) -> Bucket:
    size = rng.choice(tuple(CAPACITY))
    layers = [rng.choice(group) for group in (SAUCES, FRUITS, TOPPINGS)]
    remaining = [item for item in INGREDIENTS if item not in layers]
    layers.extend(rng.sample(remaining, rng.randint(0, CAPACITY[size] - len(layers))))
    return Bucket(size, tuple(layers))


def serve(
    order: Bucket,
    prepared: Bucket,
    *,
    stock: Mapping[str, int],
    elapsed_ms: int,
    patience_ms: int,
    baked_ms: int,
    fast_machine: bool = False,
) -> Sale:
    """Süreler müşteri gelişine göredir. Stok ve para kaydı çağırana aittir."""
    if elapsed_ms < 0:
        raise ServiceError("ORDER_NOT_ARRIVED")
    if elapsed_ms >= patience_ms:
        raise ServiceError("ORDER_EXPIRED")
    if not 0 <= baked_ms <= elapsed_ms:
        raise ServiceError("INVALID_BAKE_TIME")
    minimum, maximum = (3000, 5000) if fast_machine else (4000, 6000)
    if baked_ms < minimum:
        raise ServiceError("WAFFLE_RAW")
    if baked_ms > maximum:
        raise ServiceError("WAFFLE_BURNT")
    if len(prepared.ingredients) > CAPACITY[prepared.bucket_size]:
        raise ServiceError("BUCKET_OVERFLOW")
    used = Counter(prepared.ingredients)
    if any(stock.get(item, 0) < quantity for item, quantity in used.items()):
        raise ServiceError("OUT_OF_STOCK")

    # Bir malzemeyi başka biriyle değiştirmek tek hata sayılır.
    wanted = Counter(order.ingredients)
    mistakes = max((wanted - used).total(), (used - wanted).total())
    if order.bucket_size != prepared.bucket_size or mistakes >= 2:
        return Sale(False, 0, 0)
    return Sale(True, PRICES[order.bucket_size], 10 if mistakes == 0 else 5)
