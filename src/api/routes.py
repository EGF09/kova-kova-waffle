"""Oyunun uç noktaları."""

import hashlib
import secrets
from collections import Counter
from datetime import UTC, datetime, timedelta
from random import SystemRandom
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from src.api.errors import ApiError
from src.api.schemas import (
    DayOut,
    LeaderboardRow,
    NewPlayer,
    NewPlayerOut,
    OrderOut,
    ServeOut,
    Serving,
    StateOut,
    StockPurchase,
    UpgradePurchase,
)
from src.db import get_session
from src.db.models import GameDay, Order, Player, PlayerUpgrade, Stock
from src.game import catalog, rules

router = APIRouter(prefix="/api")


def get_now() -> datetime:
    return datetime.now(UTC)


Db = Annotated[Session, Depends(get_session)]
Now = Annotated[datetime, Depends(get_now)]
Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))]


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _find_player(db: Session, credentials: HTTPAuthorizationCredentials | None, lock: bool):
    if credentials:
        query = select(Player).where(Player.token_hash == hash_token(credentials.credentials))
        player = db.scalar(query.with_for_update() if lock else query)
        if player:
            return player
    raise ApiError(401, "INVALID_TOKEN", "Oyuncu anahtarı geçersiz.")


def current_player(db: Db, credentials: Credentials) -> Player:
    return _find_player(db, credentials, lock=False)


def locked_player(db: Db, credentials: Credentials) -> Player:
    """Aynı oyuncunun eş zamanlı işlemlerini sıraya sokar (ADR-02)."""
    return _find_player(db, credentials, lock=True)


CurrentPlayer = Annotated[Player, Depends(current_player)]
LockedPlayer = Annotated[Player, Depends(locked_player)]


def _last_day(db: Session, player: Player) -> GameDay | None:
    return db.scalar(
        select(GameDay)
        .where(GameDay.player_id == player.id)
        .order_by(GameDay.day_number.desc())
        .limit(1)
    )


def _has_waiting_order(now: datetime):
    """Gün, bekleyen veya gelecek müşteri kalmayınca biter."""
    return exists().where(
        Order.game_day_id == GameDay.id, Order.status == "open", Order.expires_at > now
    )


def _is_over(db: Session, day: GameDay, now: datetime) -> bool:
    return not db.scalar(select(_has_waiting_order(now)).where(GameDay.id == day.id))


def _require_closed_cafe(db: Session, player: Player, now: datetime) -> GameDay | None:
    day = _last_day(db, player)
    if day and not _is_over(db, day, now):
        raise ApiError(409, "DAY_IN_PROGRESS", "Önce açık olan gün bitmeli.")
    return day


def _pay(player: Player, cost: int) -> None:
    if player.money < cost:
        raise ApiError(409, "NOT_ENOUGH_MONEY", f"Para yetersiz, {cost} gerekiyor.")
    player.money -= cost


def _upgrades(db: Session, player: Player) -> list[str]:
    return list(
        db.scalars(select(PlayerUpgrade.upgrade).where(PlayerUpgrade.player_id == player.id))
    )


def _invite_next(db: Session, day: GameDay, now: datetime) -> None:
    """Müşteri ayrılınca sıradakileri öne çeker, günün bitişini de buna göre günceller."""
    orders = list(
        db.scalars(select(Order).where(Order.game_day_id == day.id).order_by(Order.arrives_at))
    )

    def left(moment: datetime) -> float:
        return (moment - now).total_seconds()

    waiting = [
        left(order.expires_at)
        for order in orders
        if order.status == "open" and order.arrives_at <= now < order.expires_at
    ]
    upcoming = [order for order in orders if order.status == "open" and order.arrives_at > now]
    planned = [(left(order.arrives_at), left(order.expires_at)) for order in upcoming]
    moved = rules.pull_forward(day.day_number, waiting, planned)
    for order, (arrives, expires) in zip(upcoming, moved, strict=True):
        order.arrives_at = now + timedelta(seconds=arrives)
        order.expires_at = now + timedelta(seconds=expires)
    day.ends_at = max(order.expires_at for order in orders)


def _state(db: Session, player: Player, now: datetime) -> StateOut:
    stock = db.scalars(select(Stock).where(Stock.player_id == player.id))
    day = _last_day(db, player)
    day_out = None
    if day:
        orders = db.scalars(
            select(Order).where(Order.game_day_id == day.id).order_by(Order.arrives_at)
        )
        day_out = DayOut(
            day_number=day.day_number,
            started_at=day.started_at,
            ends_at=day.ends_at,
            is_over=_is_over(db, day, now),
            orders=[OrderOut.model_validate(order) for order in orders],
        )
    return StateOut(
        nickname=player.nickname,
        money=player.money,
        total_earned=player.total_earned,
        stock={row.ingredient: row.quantity for row in stock},
        upgrades=_upgrades(db, player),
        day=day_out,
        game_finished=bool(day_out and day_out.is_over and day_out.day_number >= catalog.LAST_DAY),
        server_time=now,
    )


@router.get("/catalog")
def get_catalog() -> dict:
    """Ekranın fiyat ve kapasiteleri ayrıca yazmaması için."""
    return {
        "capacity": catalog.CAPACITY,
        "bucket_prices": catalog.BUCKET_PRICES,
        "ingredient_prices": catalog.INGREDIENT_PRICES,
        "upgrade_prices": catalog.UPGRADE_PRICES,
        "bake_range_ms": rules.bake_range_ms([]),
        "fast_bake_range_ms": rules.bake_range_ms([catalog.Upgrade.FAST_MACHINE]),
        "last_day": catalog.LAST_DAY,
    }


@router.post("/players", status_code=201)
def create_player(body: NewPlayer, db: Db, now: Now) -> NewPlayerOut:
    token = secrets.token_urlsafe(32)
    player = Player(
        nickname=body.nickname,
        token_hash=hash_token(token),
        money=catalog.START_MONEY,
        created_at=now,
    )
    db.add(player)
    db.flush()
    db.add_all(Stock(player_id=player.id, ingredient=item) for item in catalog.Ingredient)
    db.commit()
    return NewPlayerOut(token=token, state=_state(db, player, now))


@router.get("/state")
def get_state(player: CurrentPlayer, db: Db, now: Now) -> StateOut:
    return _state(db, player, now)


@router.post("/stock/purchases")
def buy_stock(body: StockPurchase, player: LockedPlayer, db: Db, now: Now) -> StateOut:
    _require_closed_cafe(db, player, now)
    _pay(player, catalog.INGREDIENT_PRICES[body.ingredient] * body.quantity)
    db.get_one(Stock, (player.id, body.ingredient)).quantity += body.quantity
    db.commit()
    return _state(db, player, now)


@router.post("/upgrades")
def buy_upgrade(body: UpgradePurchase, player: LockedPlayer, db: Db, now: Now) -> StateOut:
    _require_closed_cafe(db, player, now)
    if body.upgrade in _upgrades(db, player):
        raise ApiError(409, "ALREADY_OWNED", "Bu geliştirme zaten alınmış.")
    _pay(player, catalog.UPGRADE_PRICES[body.upgrade])
    db.add(PlayerUpgrade(player_id=player.id, upgrade=body.upgrade, bought_at=now))
    db.commit()
    return _state(db, player, now)


@router.post("/days", status_code=201)
def start_day(player: LockedPlayer, db: Db, now: Now) -> StateOut:
    previous = _require_closed_cafe(db, player, now)
    day_number = previous.day_number + 1 if previous else 1
    if day_number > catalog.LAST_DAY:
        raise ApiError(409, "GAME_FINISHED", "Oyun bitti, yeni bir oyun başlatın.")

    planned = rules.generate_orders(day_number, _upgrades(db, player), SystemRandom())
    day = GameDay(
        player_id=player.id,
        day_number=day_number,
        started_at=now,
        ends_at=now + timedelta(seconds=max(order.expires_after for order in planned)),
    )
    db.add(day)
    db.flush()
    db.add_all(
        Order(
            game_day_id=day.id,
            bucket_size=order.bucket_size,
            ingredients=order.ingredients,
            arrives_at=now + timedelta(seconds=order.arrives_after),
            expires_at=now + timedelta(seconds=order.expires_after),
        )
        for order in planned
    )
    db.commit()
    return _state(db, player, now)


@router.post("/orders/{order_id}/serve")
def serve_order(order_id: UUID, body: Serving, player: LockedPlayer, db: Db, now: Now) -> ServeOut:
    row = db.execute(
        select(Order, GameDay)
        .join(GameDay, GameDay.id == Order.game_day_id)
        .where(Order.id == order_id, GameDay.player_id == player.id)
    ).one_or_none()
    if row is None:
        raise ApiError(404, "ORDER_NOT_FOUND", "Sipariş bulunamadı.")
    order, day = row
    if order.status != "open":
        raise ApiError(409, "ORDER_CLOSED", "Bu sipariş daha önce kapandı.")
    timing = rules.timing_error(
        (now - order.arrives_at).total_seconds(),
        (order.expires_at - order.arrives_at).total_seconds(),
    )
    if timing:
        message = (
            "Müşteri henüz gelmedi." if timing == "ORDER_NOT_ARRIVED" else "Müşterinin sabrı bitti."
        )
        raise ApiError(409, timing, message)
    if timedelta(milliseconds=body.baked_ms) > now - day.started_at:
        raise ApiError(422, "INVALID_BAKE_TIME", "Pişirme gün başlamadan önce başlayamaz.")
    rules.check_capacity(body.bucket_size, body.ingredients)
    rules.check_waffle(body.baked_ms, _upgrades(db, player))

    stock = {
        row.ingredient: row for row in db.scalars(select(Stock).filter_by(player_id=player.id))
    }
    used = Counter(body.ingredients)
    if not rules.has_stock({item: row.quantity for item, row in stock.items()}, used):
        raise ApiError(409, "OUT_OF_STOCK", "Malzeme yetersiz.")
    for item, count in used.items():
        stock[item].quantity -= count

    patience_left = (order.expires_at - now) / (order.expires_at - order.arrives_at)
    result = rules.evaluate(
        catalog.Bucket(order.bucket_size),
        order.ingredients,
        body.bucket_size,
        body.ingredients,
        patience_left,
    )
    order.status = "served" if result.accepted else "rejected"
    order.payment, order.tip, order.served_at = result.payment, result.tip, now
    player.money += result.payment + result.tip
    player.total_earned += result.payment + result.tip
    _invite_next(db, day, now)
    db.commit()
    return ServeOut(
        accepted=result.accepted,
        mistakes=result.mistakes,
        payment=result.payment,
        tip=result.tip,
        money=player.money,
    )


@router.get("/leaderboard")
def get_leaderboard(db: Db, now: Now) -> list[LeaderboardRow]:
    players = db.scalars(
        select(Player)
        .join(GameDay, GameDay.player_id == Player.id)
        .where(GameDay.day_number == catalog.LAST_DAY, ~_has_waiting_order(now))
        .order_by(Player.total_earned.desc(), Player.created_at)
        .limit(20)
    )
    return [
        LeaderboardRow(rank=rank, nickname=player.nickname, total_earned=player.total_earned)
        for rank, player in enumerate(players, start=1)
    ]
