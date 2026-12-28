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
from sqlalchemy import and_, delete, exists, func, or_, select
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


def _is_broke(now: datetime):
    return and_(Player.broke_at.is_not(None), Player.broke_at <= now)


def _day_is_over(now: datetime):
    """Beş günlük oyunda müşteri kalmayınca veya oyuncunun yapacak şeyi kalmayınca biter.

    Sonsuz modda gün, kaçan ve kovayı almayan müşteriler canları bitirince kapanır.
    """
    missed = (
        select(func.count())
        .select_from(Order)
        .where(
            Order.game_day_id == GameDay.id,
            or_(
                Order.status == "rejected",
                and_(Order.status == "open", Order.expires_at <= now),
            ),
        )
        .correlate(GameDay)
        .scalar_subquery()
    )
    return or_(
        and_(Player.mode == catalog.Mode.CLASSIC, or_(~_has_waiting_order(now), _is_broke(now))),
        and_(Player.mode == catalog.Mode.ENDLESS, missed >= catalog.ENDLESS_LIVES),
    )


def _is_over(db: Session, day: GameDay, now: datetime) -> bool:
    return db.scalars(
        select(_day_is_over(now))
        .select_from(GameDay)
        .join(Player, Player.id == GameDay.player_id)
        .where(GameDay.id == day.id)
    ).one()


def _reviews(now: datetime):
    """Ayrılan müşterilerin yıldız toplamı, sayısı ve bunların servis almayanları, oyuncu başına."""
    unserved = func.count().filter(Order.status != "served")
    return (
        select(GameDay.player_id, func.sum(Order.stars), func.count(), unserved)
        .join(Order, Order.game_day_id == GameDay.id)
        .join(Player, Player.id == GameDay.player_id)
        .where(
            Order.stars.is_not(None),
            # Büfe erken kapandıysa sıradaki müşteriler de eli boş dönmüştür.
            or_(Order.status != "open", Order.expires_at <= now, _is_broke(now)),
        )
        .group_by(GameDay.player_id)
    )


def _average(mode: str, stars: int, reviews: int, unserved: int) -> float:
    if mode == catalog.Mode.ENDLESS:
        # Oyun bittikten sonra süresi dolan müşteriler sayılmaz, puan can bitince sabitlenir.
        late = max(0, unserved - catalog.ENDLESS_LIVES)
        stars, reviews = stars - late * rules.MISSED_STARS, reviews - late
    return rules.restaurant_rating(stars, reviews)


def _rating(db: Session, player: Player, now: datetime, without: GameDay | None = None) -> float:
    query = _reviews(now).where(GameDay.player_id == player.id)
    if without:
        query = query.where(GameDay.id != without.id)
    row = db.execute(query).one_or_none()
    return _average(player.mode, *row[1:]) if row else rules.START_RATING


def _low_rating_days(db: Session, player: Player, day: GameDay, now: datetime) -> int:
    """Biten son gün dahil, puanın düşük kaldığı üst üste gün sayısı. En fazla 2 döner."""
    rated = set(
        db.scalars(
            select(GameDay.day_number)
            .join(Order, Order.game_day_id == GameDay.id)
            .where(GameDay.player_id == player.id, Order.stars.is_not(None))
        )
    )
    # Puan sisteminden önce oynanan günler sayılmaz.
    if day.day_number not in rated or _rating(db, player, now) > rules.LOW_RATING:
        return 0
    before = _rating(db, player, now, without=day)
    return 2 if day.day_number - 1 in rated and before <= rules.LOW_RATING else 1


def _bankruptcy(db: Session, player: Player, day: GameDay | None, now: datetime) -> str | None:
    """Biten günden sonra oyunun sürüp sürmeyeceği. Son günü bitiren oyuncu iflas etmez."""
    if player.mode == catalog.Mode.ENDLESS or not day or day.day_number >= catalog.LAST_DAY:
        return None
    if not _is_over(db, day, now):
        return None
    if player.broke_at and player.broke_at <= now:
        return "money"
    if player.money < catalog.CHEAPEST_INGREDIENT and not any(_stock(db, player).values()):
        return "money"
    return "rating" if _low_rating_days(db, player, day, now) == 2 else None


def _update_broke_at(db: Session, player: Player, day: GameDay, now: datetime) -> None:
    """Para ve stok yalnızca servisle değiştiği için servisten ve gün açıldıktan sonra yeter."""
    player.broke_at = None
    if player.money >= catalog.CHEAPEST_INGREDIENT:
        return
    orders = db.scalars(
        select(Order).where(
            Order.game_day_id == day.id, Order.status == "open", Order.expires_at > now
        )
    )
    waiting = [(order.ingredients, (order.expires_at - now).total_seconds()) for order in orders]
    seconds = rules.broke_after(_stock(db, player), waiting)
    if seconds is not None:
        player.broke_at = now + timedelta(seconds=seconds)


def _stock(db: Session, player: Player) -> dict[str, int]:
    rows = db.scalars(select(Stock).where(Stock.player_id == player.id))
    return {row.ingredient: row.quantity for row in rows}


def _require_closed_cafe(db: Session, player: Player, now: datetime) -> GameDay | None:
    day = _last_day(db, player)
    if day and not _is_over(db, day, now):
        raise ApiError(409, "DAY_IN_PROGRESS", "Önce açık olan gün bitmeli.")
    if _bankruptcy(db, player, day, now):
        raise ApiError(409, "BANKRUPT", "Büfe iflas etti, yeni bir oyun başlatın.")
    return day


def _require_shop(player: Player) -> None:
    if player.mode == catalog.Mode.ENDLESS:
        raise ApiError(409, "NO_SHOP", "Sonsuz modda alışveriş yok, malzemeler sınırsız.")


def _add_orders(
    db: Session, day: GameDay, planned: list[rules.PlannedOrder], now: datetime
) -> None:
    db.add_all(
        Order(
            game_day_id=day.id,
            customer_type=order.customer_type,
            bucket_size=order.bucket_size,
            ingredients=order.ingredients,
            arrives_at=now + timedelta(seconds=order.arrives_after),
            expires_at=now + timedelta(seconds=order.expires_after),
            stars=rules.MISSED_STARS,
        )
        for order in planned
    )
    day.ends_at = now + timedelta(seconds=max(order.expires_after for order in planned))


def _plan_next_customers(db: Session, day: GameDay, now: datetime) -> None:
    """Sonsuz modda henüz gelmeyenleri siler, yerlerine şu ana göre yenilerini planlar."""
    served = db.scalar(
        select(func.count())
        .select_from(Order)
        .where(Order.game_day_id == day.id, Order.status == "served")
    )
    # Kapıdaki müşteri ekrana gelmiş olabilir, ona dokunulmaz.
    at_the_door = now + timedelta(seconds=2)
    db.execute(
        delete(Order)
        .where(Order.game_day_id == day.id, Order.status == "open", Order.arrives_at > at_the_door)
        .execution_options(synchronize_session=False)
    )
    waiting = db.scalars(
        select(Order.expires_at).where(
            Order.game_day_id == day.id, Order.status == "open", Order.expires_at > now
        )
    )
    seconds = [(expires_at - now).total_seconds() for expires_at in waiting]
    _add_orders(db, day, rules.plan_endless(served, seconds, SystemRandom()), now)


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
    day = _last_day(db, player)
    day_out = None
    rating = _rating(db, player, now)
    last_day = 1 if player.mode == catalog.Mode.ENDLESS else catalog.LAST_DAY
    if day:
        orders = db.scalars(
            select(Order).where(Order.game_day_id == day.id).order_by(Order.arrives_at)
        )
        opening_rating = _rating(db, player, now, without=day)
        day_out = DayOut(
            day_number=day.day_number,
            started_at=day.started_at,
            ends_at=min(day.ends_at, player.broke_at or day.ends_at),
            is_over=_is_over(db, day, now),
            opening_rating=opening_rating,
            orders=[OrderOut.model_validate(order) for order in orders],
        )
        if player.mode == catalog.Mode.CLASSIC and not day_out.is_over:
            rating = opening_rating  # Beş günlük oyunda puan gün bitince değişir.
    next_day = day.day_number + 1 if day else 1
    bankrupt = _bankruptcy(db, player, day, now)
    warning = (
        bool(day_out and day_out.is_over and not bankrupt and next_day < last_day)
        and _low_rating_days(db, player, day, now) == 1
    )
    return StateOut(
        nickname=player.nickname,
        mode=player.mode,
        money=player.money,
        total_earned=player.total_earned,
        rating=rating,
        next_customers=rules.customer_count(next_day, rating) if next_day <= last_day else None,
        stock=_stock(db, player),
        upgrades=_upgrades(db, player),
        day=day_out,
        game_finished=bool(
            bankrupt or day_out and day_out.is_over and day_out.day_number >= last_day
        ),
        bankrupt=bankrupt,
        rating_warning=warning,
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
        "endless_lives": catalog.ENDLESS_LIVES,
        "special_customers": catalog.SPECIAL_CUSTOMERS,
    }


@router.post("/players", status_code=201)
def create_player(body: NewPlayer, db: Db, now: Now) -> NewPlayerOut:
    token = secrets.token_urlsafe(32)
    endless = body.mode == catalog.Mode.ENDLESS
    player = Player(
        nickname=body.nickname,
        mode=body.mode,
        token_hash=hash_token(token),
        money=0 if endless else catalog.START_MONEY,
        created_at=now,
    )
    db.add(player)
    db.flush()
    if endless:
        # Alışveriş olmadığı için ikinci makine baştan açıktır.
        machine = catalog.Upgrade.SECOND_MACHINE
        db.add(PlayerUpgrade(player_id=player.id, upgrade=machine, bought_at=now))
    else:
        db.add_all(Stock(player_id=player.id, ingredient=item) for item in catalog.Ingredient)
    db.commit()
    return NewPlayerOut(token=token, state=_state(db, player, now))


@router.get("/state")
def get_state(player: CurrentPlayer, db: Db, now: Now) -> StateOut:
    return _state(db, player, now)


@router.post("/stock/purchases")
def buy_stock(body: StockPurchase, player: LockedPlayer, db: Db, now: Now) -> StateOut:
    _require_shop(player)
    _require_closed_cafe(db, player, now)
    _pay(player, catalog.INGREDIENT_PRICES[body.ingredient] * body.quantity)
    db.get_one(Stock, (player.id, body.ingredient)).quantity += body.quantity
    db.commit()
    return _state(db, player, now)


@router.post("/upgrades")
def buy_upgrade(body: UpgradePurchase, player: LockedPlayer, db: Db, now: Now) -> StateOut:
    _require_shop(player)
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
    endless = player.mode == catalog.Mode.ENDLESS
    if day_number > (1 if endless else catalog.LAST_DAY):
        raise ApiError(409, "GAME_FINISHED", "Oyun bitti, yeni bir oyun başlatın.")

    day = GameDay(player_id=player.id, day_number=day_number, started_at=now, ends_at=now)
    db.add(day)
    db.flush()
    if endless:
        _plan_next_customers(db, day, now)
    else:
        rating = _rating(db, player, now, without=day)
        planned = rules.generate_orders(day_number, _upgrades(db, player), SystemRandom(), rating)
        _add_orders(db, day, planned, now)
        db.flush()
        _update_broke_at(db, player, day, now)
    db.commit()
    return _state(db, player, now)


def _use_stock(db: Session, player: Player, ingredients: list[catalog.Ingredient]) -> None:
    stock = {
        row.ingredient: row for row in db.scalars(select(Stock).filter_by(player_id=player.id))
    }
    used = Counter(ingredients)
    if not rules.has_stock({item: row.quantity for item, row in stock.items()}, used):
        raise ApiError(409, "OUT_OF_STOCK", "Malzeme yetersiz.")
    for item, count in used.items():
        stock[item].quantity -= count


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
    endless = player.mode == catalog.Mode.ENDLESS
    if endless and _is_over(db, day, now):
        raise ApiError(409, "GAME_FINISHED", "Canların bitti, oyun sona erdi.")
    if player.broke_at and player.broke_at <= now:
        raise ApiError(409, "BANKRUPT", "Malzemen ve paran bitti, büfe kapandı.")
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

    if not endless:
        _use_stock(db, player, body.ingredients)

    patience_left = (order.expires_at - now) / (order.expires_at - order.arrives_at)
    result = rules.evaluate(
        catalog.Bucket(order.bucket_size),
        order.ingredients,
        body.bucket_size,
        body.ingredients,
        patience_left,
        catalog.Customer(order.customer_type),
        _rating(db, player, now, without=None if endless else day),
    )
    order.status = "served" if result.accepted else "rejected"
    order.payment, order.tip, order.served_at = result.payment, result.tip, now
    order.stars = result.stars
    player.money += result.payment + result.tip
    player.total_earned += result.payment + result.tip
    if not endless:
        _invite_next(db, day, now)
        db.flush()
        _update_broke_at(db, player, day, now)
    elif not _is_over(db, day, now):
        _plan_next_customers(db, day, now)
    db.commit()
    return ServeOut(
        accepted=result.accepted,
        mistakes=result.mistakes,
        payment=result.payment,
        tip=result.tip,
        stars=result.stars,
        money=player.money,
    )


@router.get("/leaderboard")
def get_leaderboard(
    db: Db, now: Now, mode: catalog.Mode = catalog.Mode.CLASSIC
) -> list[LeaderboardRow]:
    last_day = 1 if mode == catalog.Mode.ENDLESS else catalog.LAST_DAY
    players = db.scalars(
        select(Player)
        .join(GameDay, GameDay.player_id == Player.id)
        .where(Player.mode == mode, GameDay.day_number == last_day, _day_is_over(now))
        .order_by(Player.total_earned.desc(), Player.created_at)
        .limit(20)
    ).all()
    reviews = _reviews(now).where(GameDay.player_id.in_([player.id for player in players]))
    ratings = {row[0]: _average(mode, *row[1:]) for row in db.execute(reviews)}
    return [
        LeaderboardRow(
            rank=rank,
            nickname=player.nickname,
            total_earned=player.total_earned,
            rating=ratings.get(player.id),
        )
        for rank, player in enumerate(players, start=1)
    ]
