from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_staff_user
from app.core.database import get_db
from app.models.payments import Payment
from app.models.staff import StaffUser
from app.schemas.payment import PaymentRead, PaymentRejectRequest
from app.services.payment_service import payment_service

router = APIRouter(prefix="/admin/payments", tags=["admin-payments"])


@router.get("", response_model=list[PaymentRead])
async def list_payments(
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
) -> list[PaymentRead]:
    result = await session.execute(select(Payment).order_by(Payment.created_at.desc()))
    return list(result.scalars().all())


@router.get("/{payment_id}", response_model=PaymentRead)
async def get_payment(
    payment_id: UUID,
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
) -> PaymentRead:
    return await payment_service.get_payment(session, payment_id)


@router.post("/{payment_id}/confirm", response_model=PaymentRead)
async def confirm_payment(
    payment_id: UUID,
    session: AsyncSession = Depends(get_db),
    user: StaffUser = Depends(get_current_staff_user),
) -> PaymentRead:
    return await payment_service.confirm_payment(session, payment_id, user.id)


@router.post("/{payment_id}/reject", response_model=PaymentRead)
async def reject_payment(
    payment_id: UUID,
    payload: PaymentRejectRequest,
    session: AsyncSession = Depends(get_db),
    user: StaffUser = Depends(get_current_staff_user),
) -> PaymentRead:
    return await payment_service.reject_payment(session, payment_id, user.id, payload.reason)
