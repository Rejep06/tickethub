from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.enums import AuditActorType, OrderStatus, PaymentStatus, SeatStatus
from app.core.enums import FileKind
from app.models.events import EventSeat
from app.models.orders import Order
from app.models.payments import Payment, PaymentProof
from app.services.audit_service import audit_service
from app.services.file_service import file_service


class PaymentService:
    async def get_payment(self, session: AsyncSession, payment_id: UUID) -> Payment:
        result = await session.execute(
            select(Payment)
            .options(selectinload(Payment.order).selectinload(Order.items), selectinload(Payment.proofs))
            .where(Payment.id == payment_id)
        )
        payment = result.scalar_one_or_none()
        if not payment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Платеж не найден")
        return payment

    async def attach_proof_from_upload(
        self,
        session: AsyncSession,
        *,
        payment_id: UUID,
        upload: UploadFile,
        customer_id: UUID | None,
        note: str | None = None,
    ) -> Payment:
        payment = await self.get_payment(session, payment_id)
        order = payment.order
        if order.status != OrderStatus.WAITING_PAYMENT:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Чек уже загружен или заказ закрыт")
        if payment.expires_at and payment.expires_at < datetime.now(UTC):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Время на оплату истекло")

        file_record = await file_service.save_upload(
            session,
            upload,
            kind=FileKind.PAYMENT_PROOF,
            uploaded_by_customer_id=customer_id,
        )
        session.add(
            PaymentProof(
                payment_id=payment.id,
                file_id=file_record.id,
                uploaded_by_customer_id=customer_id,
                note=note,
                created_at=datetime.now(UTC),
            )
        )

        payment.status = PaymentStatus.PROOF_SENT
        order.status = OrderStatus.PAYMENT_PROOF_SENT

        seat_ids = [item.event_seat_id for item in order.items if item.event_seat_id]
        if seat_ids:
            result = await session.execute(select(EventSeat).where(EventSeat.id.in_(seat_ids)).with_for_update())
            for seat in result.scalars().all():
                if seat.status == SeatStatus.RESERVED:
                    seat.reserved_until = None

        await audit_service.log(
            session,
            actor_type=AuditActorType.CUSTOMER,
            actor_customer_id=str(customer_id) if customer_id else None,
            action="payment.proof_uploaded",
            entity_type="payment",
            entity_id=str(payment.id),
            metadata_json={"order_id": str(order.id)},
        )
        await session.commit()
        return await self.get_payment(session, payment.id)

    async def attach_proof_from_bytes(
        self,
        session: AsyncSession,
        *,
        payment_id: UUID,
        content: bytes,
        original_name: str,
        mime_type: str | None,
        customer_id: UUID | None,
        note: str | None = None,
    ) -> Payment:
        payment = await self.get_payment(session, payment_id)
        order = payment.order
        if order.status != OrderStatus.WAITING_PAYMENT:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Чек уже загружен или заказ закрыт")
        if payment.expires_at and payment.expires_at < datetime.now(UTC):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Время на оплату истекло")

        file_record = await file_service.save_bytes(
            session,
            content,
            original_name=original_name,
            mime_type=mime_type,
            kind=FileKind.PAYMENT_PROOF,
            uploaded_by_customer_id=customer_id,
        )
        session.add(
            PaymentProof(
                payment_id=payment.id,
                file_id=file_record.id,
                uploaded_by_customer_id=customer_id,
                note=note,
                created_at=datetime.now(UTC),
            )
        )

        payment.status = PaymentStatus.PROOF_SENT
        order.status = OrderStatus.PAYMENT_PROOF_SENT

        seat_ids = [item.event_seat_id for item in order.items if item.event_seat_id]
        if seat_ids:
            result = await session.execute(select(EventSeat).where(EventSeat.id.in_(seat_ids)).with_for_update())
            for seat in result.scalars().all():
                if seat.status == SeatStatus.RESERVED:
                    seat.reserved_until = None

        await session.commit()
        return await self.get_payment(session, payment.id)

    async def confirm_payment(self, session: AsyncSession, payment_id: UUID, staff_user_id: UUID) -> Payment:
        payment = await self.get_payment(session, payment_id)
        order = payment.order
        if order.status != OrderStatus.PAYMENT_PROOF_SENT:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Заказ не ожидает подтверждения оплаты")

        payment.status = PaymentStatus.CONFIRMED
        payment.confirmed_by_staff_user_id = staff_user_id
        payment.confirmed_at = datetime.now(UTC)
        order.status = OrderStatus.PAID
        order.paid_at = datetime.now(UTC)
        order.payment_deadline_at = None

        seat_ids = [item.event_seat_id for item in order.items if item.event_seat_id]
        if seat_ids:
            result = await session.execute(select(EventSeat).where(EventSeat.id.in_(seat_ids)).with_for_update())
            for seat in result.scalars().all():
                seat.status = SeatStatus.SOLD
                seat.reserved_until = None

        await audit_service.log(
            session,
            actor_type=AuditActorType.STAFF,
            actor_staff_user_id=str(staff_user_id),
            action="payment.confirmed",
            entity_type="payment",
            entity_id=str(payment.id),
            metadata_json={"order_id": str(order.id)},
        )
        await session.commit()
        return await self.get_payment(session, payment.id)

    async def reject_payment(self, session: AsyncSession, payment_id: UUID, staff_user_id: UUID, reason: str) -> Payment:
        payment = await self.get_payment(session, payment_id)
        order = payment.order
        if order.status not in [OrderStatus.PAYMENT_PROOF_SENT, OrderStatus.WAITING_PAYMENT]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Заказ не ожидает подтверждения")

        payment.status = PaymentStatus.REJECTED
        payment.rejection_reason = reason
        order.status = OrderStatus.CANCELLED
        order.cancelled_at = datetime.now(UTC)
        order.note = reason

        seat_ids = [item.event_seat_id for item in order.items if item.event_seat_id]
        if seat_ids:
            result = await session.execute(select(EventSeat).where(EventSeat.id.in_(seat_ids)).with_for_update())
            for seat in result.scalars().all():
                if seat.status in [SeatStatus.RESERVED, SeatStatus.SOLD]:
                    seat.status = SeatStatus.FREE
                    seat.reserved_until = None

        await audit_service.log(
            session,
            actor_type=AuditActorType.STAFF,
            actor_staff_user_id=str(staff_user_id),
            action="payment.rejected",
            entity_type="payment",
            entity_id=str(payment.id),
            metadata_json={"order_id": str(order.id), "reason": reason},
        )
        await session.commit()
        return await self.get_payment(session, payment.id)


payment_service = PaymentService()
