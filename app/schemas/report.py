from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class DashboardSummary(BaseModel):
    sold_tickets: int
    revenue: Decimal
    remaining_tickets: int
    total_orders: int


class EventSalesMetric(BaseModel):
    event_id: UUID
    event_title: str
    sold_tickets: int
    revenue: Decimal
