from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_staff_user
from app.core.database import get_db
from app.models.staff import StaffUser
from app.schemas.order import CancelOrderRequest, OrderRead
from app.services.order_service import order_service

router = APIRouter(prefix="/admin/orders", tags=["admin-orders"])


@router.get("", response_model=list[OrderRead])
async def list_orders(
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
) -> list[OrderRead]:
    return await order_service.list_admin_orders(session)


@router.get("/{order_id}", response_model=OrderRead)
async def get_order(
    order_id: UUID,
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
) -> OrderRead:
    return await order_service.get_order(session, order_id)


@router.post("/{order_id}/cancel", response_model=OrderRead)
async def cancel_order(
    order_id: UUID,
    payload: CancelOrderRequest,
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
) -> OrderRead:
    return await order_service.cancel_order(session, order_id, reason=payload.reason)
