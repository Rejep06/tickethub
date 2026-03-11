from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from app.core.enums import PaymentMethod, PaymentStatus
from app.schemas.common import ORMModel


class PaymentRead(ORMModel):
    id: UUID
    order_id: UUID
    method: PaymentMethod
    status: PaymentStatus
    amount: Decimal
    expires_at: datetime | None
    confirmed_at: datetime | None
    rejection_reason: str | None


class PaymentRejectRequest(BaseModel):
    reason: str


class PaymentProofRead(ORMModel):
    id: UUID
    payment_id: UUID
    file_id: UUID
    note: str | None
    created_at: datetime
