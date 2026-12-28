"""İstek ve yanıt biçimleri."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from src.game.catalog import Bucket, Customer, Ingredient, Mode, Upgrade

Nickname = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=2, max_length=20, pattern=r"^[\p{L}\p{N} ._-]+$"
    ),
]


class NewPlayer(BaseModel):
    nickname: Nickname
    mode: Mode = Mode.CLASSIC


class StockPurchase(BaseModel):
    ingredient: Ingredient
    quantity: int = Field(ge=1, le=99)


class UpgradePurchase(BaseModel):
    upgrade: Upgrade


class Serving(BaseModel):
    bucket_size: Bucket
    baked_ms: int = Field(ge=0, le=600_000)
    ingredients: list[Ingredient] = Field(max_length=20)


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    customer_type: Customer
    bucket_size: Bucket
    ingredients: list[Ingredient]
    arrives_at: datetime
    expires_at: datetime
    status: str
    payment: int
    tip: int
    stars: int | None


class DayOut(BaseModel):
    day_number: int
    started_at: datetime
    ends_at: datetime
    is_over: bool
    opening_rating: float
    orders: list[OrderOut]


class StateOut(BaseModel):
    nickname: str
    mode: Mode
    money: int
    total_earned: int
    rating: float
    next_customers: int | None  # sıradaki günün müşteri sayısı
    stock: dict[Ingredient, int]
    upgrades: list[Upgrade]
    day: DayOut | None
    game_finished: bool
    bankrupt: Literal["money", "rating"] | None
    rating_warning: bool  # sıradaki gün de düşük puanla biterse büfe iflas eder
    server_time: datetime


class NewPlayerOut(BaseModel):
    token: str
    state: StateOut


class ServeOut(BaseModel):
    accepted: bool
    mistakes: int
    payment: int
    tip: int
    stars: int
    money: int


class LeaderboardRow(BaseModel):
    rank: int
    nickname: str
    total_earned: int
    rating: float | None  # puan sisteminden önce biten oyunlarda boş
