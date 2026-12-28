"""Oyundaki sabit kodlar, kapasiteler ve fiyatlar."""

from enum import StrEnum


class Bucket(StrEnum):
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"


class Ingredient(StrEnum):
    MILK_CHOCOLATE = "milk_chocolate"
    WHITE_CHOCOLATE = "white_chocolate"
    DARK_CHOCOLATE = "dark_chocolate"
    STRAWBERRY = "strawberry"
    BANANA = "banana"
    KIWI = "kiwi"
    BLUEBERRY = "blueberry"
    PISTACHIO = "pistachio"
    HAZELNUT = "hazelnut"
    SPRINKLES = "sprinkles"


class Upgrade(StrEnum):
    FAST_MACHINE = "fast_machine"
    SECOND_MACHINE = "second_machine"
    PATIENT_CUSTOMERS = "patient_customers"


class Customer(StrEnum):
    NORMAL = "normal"
    HASTY = "hasty"
    GOURMET = "gourmet"


class Mode(StrEnum):
    CLASSIC = "classic"  # beş gün, stok ve alışveriş var
    ENDLESS = "endless"  # tek uzun gün, malzeme sınırsız, can bitince oyun biter


SAUCES = (Ingredient.MILK_CHOCOLATE, Ingredient.WHITE_CHOCOLATE, Ingredient.DARK_CHOCOLATE)

CAPACITY = {Bucket.SMALL: 3, Bucket.MEDIUM: 5, Bucket.LARGE: 7}
BUCKET_NAMES = {Bucket.SMALL: "Küçük", Bucket.MEDIUM: "Orta", Bucket.LARGE: "Büyük"}
BUCKET_PRICES = {Bucket.SMALL: 30, Bucket.MEDIUM: 50, Bucket.LARGE: 70}

INGREDIENT_PRICES = {
    Ingredient.MILK_CHOCOLATE: 3,
    Ingredient.WHITE_CHOCOLATE: 3,
    Ingredient.DARK_CHOCOLATE: 3,
    Ingredient.STRAWBERRY: 4,
    Ingredient.BANANA: 3,
    Ingredient.KIWI: 4,
    Ingredient.BLUEBERRY: 5,
    Ingredient.PISTACHIO: 6,
    Ingredient.HAZELNUT: 4,
    Ingredient.SPRINKLES: 2,
}

UPGRADE_PRICES = {
    Upgrade.FAST_MACHINE: 150,
    Upgrade.SECOND_MACHINE: 200,
    Upgrade.PATIENT_CUSTOMERS: 120,
}

PATIENCE_FACTORS = {Customer.NORMAL: 1, Customer.HASTY: 0.7, Customer.GOURMET: 1}
TIP_FACTORS = {Customer.NORMAL: 1, Customer.HASTY: 2, Customer.GOURMET: 2}

# Beş günlük oyunda her günün özel müşterileri. Kalan müşteriler normaldir.
SPECIAL_CUSTOMERS = {
    2: [Customer.HASTY],
    3: [Customer.HASTY, Customer.GOURMET],
    4: [Customer.HASTY] * 2 + [Customer.GOURMET],
    5: [Customer.HASTY] * 2 + [Customer.GOURMET] * 2,
}

START_MONEY = 140
CHEAPEST_INGREDIENT = min(INGREDIENT_PRICES.values())
LAST_DAY = 5
ENDLESS_LIVES = 3
