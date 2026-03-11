from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_staff_user
from app.core.database import get_db
from app.models.staff import StaffUser
from app.schemas.order import DeliveryRead
from app.services.delivery_service import delivery_service

router = APIRouter(prefix="/admin/deliveries", tags=["admin-deliveries"])


@router.post("/{order_item_id}/telegram", response_model=DeliveryRead)
async def send_ticket_to_telegram(
    order_item_id: UUID,
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db),
    user: StaffUser = Depends(get_current_staff_user),
) -> DeliveryRead:
    return await delivery_service.send_via_telegram(
        session,
        order_item_id=order_item_id,
        staff_user_id=user.id,
        upload=file,
    )


@router.post("/{order_item_id}/email", response_model=DeliveryRead)
async def send_ticket_to_email(
    order_item_id: UUID,
    email: str = Form(...),
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db),
    user: StaffUser = Depends(get_current_staff_user),
) -> DeliveryRead:
    return await delivery_service.send_via_email(
        session,
        order_item_id=order_item_id,
        staff_user_id=user.id,
        upload=file,
        email=email,
    )
