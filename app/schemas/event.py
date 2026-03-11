from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.enums import EventStatus, EventType, SeatMapMode, SeatStatus
from app.schemas.common import ORMModel


class EventCreate(BaseModel):
    title: str
    description: str | None = None
    event_type: EventType
    organizer_name: str | None = None
    city: str | None = None
    venue_name: str | None = None
    venue_address: str | None = None
    starts_at: datetime
    ends_at: datetime | None = None
    sales_start_at: datetime
    sales_end_at: datetime
    has_seat_map: bool = False


class EventUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    event_type: EventType | None = None
    organizer_name: str | None = None
    city: str | None = None
    venue_name: str | None = None
    venue_address: str | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    sales_start_at: datetime | None = None
    sales_end_at: datetime | None = None
    has_seat_map: bool | None = None
    status: EventStatus | None = None


class TicketCategoryCreate(BaseModel):
    name: str
    description: str | None = None
    price_amount: Decimal
    stock_total: int | None = Field(default=None, ge=0)
    is_active: bool = True
    sort_order: int = 0


class TicketCategoryUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    price_amount: Decimal | None = None
    stock_total: int | None = Field(default=None, ge=0)
    is_active: bool | None = None
    sort_order: int | None = None


class TicketCategoryRead(ORMModel):
    id: UUID
    event_id: UUID
    name: str
    description: str | None
    price_amount: Decimal
    stock_total: int | None
    is_active: bool
    sort_order: int


class EventRead(ORMModel):
    id: UUID
    title: str
    description: str | None
    event_type: EventType
    organizer_name: str | None
    city: str | None
    venue_name: str | None
    venue_address: str | None
    starts_at: datetime
    ends_at: datetime | None
    sales_start_at: datetime
    sales_end_at: datetime
    status: EventStatus
    has_seat_map: bool
    categories: list[TicketCategoryRead] = []


class SeatMapImportRequest(BaseModel):
    mode: SeatMapMode
    data: dict[str, Any]


class SeatMapVersionRead(ORMModel):
    id: UUID
    event_id: UUID
    version: int
    mode: SeatMapMode
    raw_json: dict[str, Any]
    is_active: bool


class EventSeatRead(ORMModel):
    id: UUID
    event_id: UUID
    ticket_category_id: UUID | None
    sector_name: str | None
    row_label: str | None
    seat_number: str | None
    seat_label: str | None
    seat_code: str
    status: SeatStatus
    reserved_until: datetime | None


class PublicEventCard(BaseModel):
    id: UUID
    title: str
    starts_at: datetime
    city: str | None
    venue_name: str | None
    has_seat_map: bool
