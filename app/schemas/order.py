from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.enums import DeliveryChannel, OrderSource, OrderStatus
from app.schemas.common import ORMModel


class CartCreateRequest(BaseModel):
    source: OrderSource = OrderSource.BOT


class CartItemAddRequest(BaseModel):
    event_id: UUID
    ticket_category_id: UUID
    quantity: int = Field(default=1, ge=1, le=10)
    event_seat_id: UUID | None = None


class OrderItemRead(ORMModel):
    id: UUID
    event_id: UUID
    ticket_category_id: UUID
    event_seat_id: UUID | None
    unit_price: Decimal
    delivered_at: datetime | None
    delivery_channel: DeliveryChannel | None
    delivery_email: str | None


class OrderRead(ORMModel):
    id: UUID
    order_no: str
    customer_id: UUID
    status: OrderStatus
    source: OrderSource
    total_amount: Decimal
    payment_deadline_at: datetime | None
    paid_at: datetime | None
    cancelled_at: datetime | None
    note: str | None
    items: list[OrderItemRead] = []


class CheckoutResponse(BaseModel):
    order_id: UUID
    order_no: str
    status: OrderStatus
    total_amount: Decimal
    payment_deadline_at: datetime | None
    sbp_instructions: str


class CancelOrderRequest(BaseModel):
    reason: str | None = None


class DeliveryRead(ORMModel):
    id: UUID
    order_item_id: UUID
    channel: DeliveryChannel
    recipient_email: str | None
    recipient_telegram_chat_id: int | None
    status: str
    error_text: str | None
    sent_at: datetime | None
    created_at: datetime
