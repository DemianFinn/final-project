from sqlalchemy import JSON, UniqueConstraint
from datetime import datetime

from sqlalchemy import (
    BigInteger, String, Integer, Boolean,
    DateTime, ForeignKey, func
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[str] = mapped_column(String(100), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="employee")

class Resource(Base):
    __tablename__ = "resources"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    capacity: Mapped[int] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_booking_idempotency"
        ),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    resource_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("resources.id")
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id")
    )
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    comment: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    calendar_data_stale: Mapped[bool] = mapped_column(Boolean, default=False)
    idempotency_key: Mapped[str | None] = mapped_column(
        String(36), nullable=True
    )

    request_hash: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )

    response_snapshot: Mapped[dict | None] = mapped_column(
        JSON, nullable=True
    )

class Equipment(Base):
    __tablename__ = "equipment"

    __table_args__ = (
        UniqueConstraint(
            "resource_id",
            "name",
            name="uq_resource_equipment"
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)

    resource_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("resources.id")
    )

    name: Mapped[str] = mapped_column(String(50))