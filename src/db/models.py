"""Veritabanı tabloları."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

PLAYER_ID = "players.id"


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True)}


class Player(Base):
    __tablename__ = "players"
    __table_args__ = (CheckConstraint("money >= 0", name="money_not_negative"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    nickname: Mapped[str] = mapped_column(String(20))
    mode: Mapped[str] = mapped_column(String(10), server_default="classic")
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    money: Mapped[int]
    total_earned: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime]
    # Parası biten oyuncunun servis edebileceği son müşterinin ayrılacağı an. Gün o anda kapanır.
    broke_at: Mapped[datetime | None]


class GameDay(Base):
    __tablename__ = "game_days"
    __table_args__ = (UniqueConstraint("player_id", "day_number"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    player_id: Mapped[UUID] = mapped_column(ForeignKey(PLAYER_ID))
    day_number: Mapped[int]
    started_at: Mapped[datetime]
    ends_at: Mapped[datetime]


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint("status IN ('open', 'served', 'rejected')", name="known_status"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    game_day_id: Mapped[UUID] = mapped_column(ForeignKey("game_days.id"), index=True)
    customer_type: Mapped[str] = mapped_column(String(10), server_default="normal")
    bucket_size: Mapped[str] = mapped_column(String(10))
    ingredients: Mapped[list[str]] = mapped_column(JSON)
    arrives_at: Mapped[datetime]
    expires_at: Mapped[datetime]
    status: Mapped[str] = mapped_column(String(10), default="open")
    payment: Mapped[int] = mapped_column(default=0)
    tip: Mapped[int] = mapped_column(default=0)
    served_at: Mapped[datetime | None]
    # Kaçan müşterinin yıldızı baştan yazılır, servis bunu değiştirir. Eski siparişlerde boştur.
    stars: Mapped[int | None]


class Stock(Base):
    __tablename__ = "stock"
    __table_args__ = (CheckConstraint("quantity >= 0", name="quantity_not_negative"),)

    player_id: Mapped[UUID] = mapped_column(ForeignKey(PLAYER_ID), primary_key=True)
    ingredient: Mapped[str] = mapped_column(String(20), primary_key=True)
    quantity: Mapped[int] = mapped_column(default=0)


class PlayerUpgrade(Base):
    __tablename__ = "player_upgrades"

    player_id: Mapped[UUID] = mapped_column(ForeignKey(PLAYER_ID), primary_key=True)
    upgrade: Mapped[str] = mapped_column(String(20), primary_key=True)
    bought_at: Mapped[datetime]
