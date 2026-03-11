from __future__ import annotations

from datetime import UTC, datetime
from email.message import EmailMessage
from uuid import UUID

import aiosmtplib
from aiogram import Bot
from aiogram.types import FSInputFile
from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.enums import AuditActorType, DeliveryChannel, DeliveryStatus, FileKind, OrderStatus
from app.models.orders import Order, OrderItem, OrderItemDelivery
from app.services.audit_service import audit_service
from app.services.file_service import file_service


class DeliveryService:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def get_order_item(self, session: AsyncSession, order_item_id: UUID) -> OrderItem:
        result = await session.execute(
            select(OrderItem)
            .options(
                selectinload(OrderItem.order).selectinload(Order.customer),
                selectinload(OrderItem.order).selectinload(Order.items),
                selectinload(OrderItem.deliveries),
            )
            .where(OrderItem.id == order_item_id)
        )
        item = result.scalar_one_or_none()
        if not item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Позиция заказа не найдена")
        return item

    async def send_via_telegram(
        self,
        session: AsyncSession,
        *,
        order_item_id: UUID,
        staff_user_id: UUID,
        upload: UploadFile,
    ) -> OrderItemDelivery:
        order_item = await self.get_order_item(session, order_item_id)
        if order_item.order.status not in [OrderStatus.PAID, OrderStatus.TICKETS_SENT]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Отправлять билеты можно только по оплаченным заказам")
        customer = order_item.order.customer
        if not customer or not customer.telegram_chat_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="У клиента не найден Telegram chat_id")

        file_record = await file_service.save_upload(
            session,
            upload,
            kind=FileKind.TICKET_PDF,
            uploaded_by_staff_user_id=staff_user_id,
        )

        delivery = OrderItemDelivery(
            order_item_id=order_item.id,
            channel=DeliveryChannel.TELEGRAM,
            recipient_telegram_chat_id=customer.telegram_chat_id,
            file_id=file_record.id,
            status=DeliveryStatus.PENDING.value,
            sent_by_staff_user_id=staff_user_id,
            created_at=datetime.now(UTC),
        )
        session.add(delivery)
        await session.flush()

        try:
            bot = Bot(token=self.settings.bot_token)
            try:
                await bot.send_document(
                    chat_id=customer.telegram_chat_id,
                    document=FSInputFile(file_service.absolute_path(file_record.storage_path)),
                    caption=f"Ваш билет по заказу №{order_item.order.order_no}",
                )
            finally:
                await bot.session.close()
            delivery.status = DeliveryStatus.SENT.value
            delivery.sent_at = datetime.now(UTC)
            order_item.delivered_at = delivery.sent_at
            order_item.delivery_channel = DeliveryChannel.TELEGRAM
            if self._all_order_items_delivered(order_item.order):
                order_item.order.status = OrderStatus.TICKETS_SENT
        except Exception as exc:
            delivery.status = DeliveryStatus.FAILED.value
            delivery.error_text = str(exc)
            await session.commit()
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Ошибка отправки в Telegram: {exc}") from exc

        await audit_service.log(
            session,
            actor_type=AuditActorType.STAFF,
            actor_staff_user_id=str(staff_user_id),
            action="ticket.sent.telegram",
            entity_type="order_item",
            entity_id=str(order_item.id),
            metadata_json={"order_id": str(order_item.order_id)},
        )
        await session.commit()
        return delivery

    async def send_via_email(
        self,
        session: AsyncSession,
        *,
        order_item_id: UUID,
        staff_user_id: UUID,
        upload: UploadFile,
        email: str,
    ) -> OrderItemDelivery:
        order_item = await self.get_order_item(session, order_item_id)
        if order_item.order.status not in [OrderStatus.PAID, OrderStatus.TICKETS_SENT]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Отправлять билеты можно только по оплаченным заказам")

        file_record = await file_service.save_upload(
            session,
            upload,
            kind=FileKind.TICKET_PDF,
            uploaded_by_staff_user_id=staff_user_id,
        )

        delivery = OrderItemDelivery(
            order_item_id=order_item.id,
            channel=DeliveryChannel.EMAIL,
            recipient_email=email,
            file_id=file_record.id,
            status=DeliveryStatus.PENDING.value,
            sent_by_staff_user_id=staff_user_id,
            created_at=datetime.now(UTC),
        )
        session.add(delivery)
        await session.flush()

        message = EmailMessage()
        message["From"] = self.settings.smtp_from_email or self.settings.smtp_user or "no-reply@example.com"
        message["To"] = email
        message["Subject"] = f"Билет по заказу №{order_item.order.order_no}"
        message.set_content("Во вложении ваш билет.")

        path = file_service.absolute_path(file_record.storage_path)
        with path.open("rb") as file_obj:
            message.add_attachment(
                file_obj.read(),
                maintype="application",
                subtype="pdf",
                filename=upload.filename or "ticket.pdf",
            )

        try:
            if not self.settings.smtp_host:
                raise RuntimeError("SMTP не настроен")
            await aiosmtplib.send(
                message,
                hostname=self.settings.smtp_host,
                port=self.settings.smtp_port,
                username=self.settings.smtp_user or None,
                password=self.settings.smtp_password or None,
                start_tls=self.settings.smtp_use_tls,
            )
            delivery.status = DeliveryStatus.SENT.value
            delivery.sent_at = datetime.now(UTC)
            order_item.delivered_at = delivery.sent_at
            order_item.delivery_channel = DeliveryChannel.EMAIL
            order_item.delivery_email = email
            if self._all_order_items_delivered(order_item.order):
                order_item.order.status = OrderStatus.TICKETS_SENT
        except Exception as exc:
            delivery.status = DeliveryStatus.FAILED.value
            delivery.error_text = str(exc)
            await session.commit()
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Ошибка отправки email: {exc}") from exc

        await audit_service.log(
            session,
            actor_type=AuditActorType.STAFF,
            actor_staff_user_id=str(staff_user_id),
            action="ticket.sent.email",
            entity_type="order_item",
            entity_id=str(order_item.id),
            metadata_json={"order_id": str(order_item.order_id)},
        )
        await session.commit()
        return delivery

    def _all_order_items_delivered(self, order: Order) -> bool:
        return all(item.delivered_at is not None for item in order.items)


delivery_service = DeliveryService()
