from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import EventStatus, EventType, SeatMapMode, SeatStatus
from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Event(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "events"

    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    event_type: Mapped[EventType] = mapped_column(
        Enum(
            EventType,
            name="event_type",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
        index=True,
    )
    organizer_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    city: Mapped[str | None] = mapped_column(String(255), nullable=True)
    venue_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    venue_address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    starts_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    ends_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    sales_start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    sales_end_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    status: Mapped[EventStatus] = mapped_column(
        Enum(
            EventStatus,
            name="event_status",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
        index=True,
    )
    has_seat_map: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by_staff_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("staff_users.id", ondelete="SET NULL"),
        nullable=True,
    )
    updated_by_staff_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("staff_users.id", ondelete="SET NULL"),
        nullable=True,
    )

    categories: Mapped[list["TicketCategory"]] = relationship(back_populates="event")
    seat_map_versions: Mapped[list["SeatMapVersion"]] = relationship(
        back_populates="event"
    )
    seats: Mapped[list["EventSeat"]] = relationship(back_populates="event")
    order_items: Mapped[list["OrderItem"]] = relationship(back_populates="event")


class TicketCategory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "ticket_categories"
    __table_args__ = (
        UniqueConstraint("event_id", "name", name="uq_ticket_categories_event_name"),
    )

    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    stock_total: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    event: Mapped["Event"] = relationship(back_populates="categories")
    seats: Mapped[list["EventSeat"]] = relationship(back_populates="ticket_category")
    order_items: Mapped[list["OrderItem"]] = relationship(
        back_populates="ticket_category"
    )


class SeatMapVersion(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "seat_map_versions"
    __table_args__ = (
        UniqueConstraint(
            "event_id", "version", name="uq_seat_map_versions_event_version"
        ),
    )

    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    mode: Mapped[SeatMapMode] = mapped_column(
        Enum(
            SeatMapMode,
            name="seat_map_mode",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
    )
    raw_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False, index=True
    )
    created_by_staff_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("staff_users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    event: Mapped["Event"] = relationship(back_populates="seat_map_versions")
    seats: Mapped[list["EventSeat"]] = relationship(back_populates="seat_map_version")


class EventSeat(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "event_seats"
    __table_args__ = (
        UniqueConstraint(
            "event_id",
            "seat_map_version_id",
            "seat_code",
            name="uq_event_seats_event_version_code",
        ),
    )

    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    seat_map_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("seat_map_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ticket_category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ticket_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    sector_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    row_label: Mapped[str | None] = mapped_column(String(50), nullable=True)
    seat_number: Mapped[str | None] = mapped_column(String(50), nullable=True)
    seat_label: Mapped[str | None] = mapped_column(String(100), nullable=True)
    seat_code: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    status: Mapped[SeatStatus] = mapped_column(
        Enum(
            SeatStatus,
            name="seat_status",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
        index=True,
    )
    reserved_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False, index=True
    )

    event: Mapped["Event"] = relationship(back_populates="seats")
    seat_map_version: Mapped["SeatMapVersion"] = relationship(back_populates="seats")
    ticket_category: Mapped["TicketCategory"] = relationship(back_populates="seats")
    order_items: Mapped[list["OrderItem"]] = relationship(back_populates="event_seat")
