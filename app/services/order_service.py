from __future__ import annotations

import random
from collections import Counter
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.enums import AuditActorType, EventStatus, OrderSource, OrderStatus, PaymentMethod, PaymentStatus, SeatStatus
from app.models.events import Event, EventSeat, TicketCategory
from app.models.orders import Order, OrderItem
from app.models.payments import Payment
from app.orders.utils import recalculate_order_total
from app.payments.sbp import build_sbp_instructions
from app.services.audit_service import audit_service


def generate_order_no() -> str:
    return f"{datetime.now(UTC):%Y%m%d%H%M%S}{random.randint(100, 999)}"


class OrderService:
    waiting_payment_timeout = timedelta(minutes=10)

    async def create_cart(self, session: AsyncSession, customer_id: UUID, source: OrderSource) -> Order:
        order = Order(
            order_no=generate_order_no(),
            customer_id=customer_id,
            status=OrderStatus.CREATED,
            source=source,
            total_amount=Decimal("0.00"),
        )
        session.add(order)
        await session.commit()
        await session.refresh(order)
        return order

    async def get_or_create_open_cart(self, session: AsyncSession, customer_id: UUID, source: OrderSource) -> Order:
        result = await session.execute(
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.customer_id == customer_id, Order.status == OrderStatus.CREATED)
            .order_by(Order.created_at.desc())
        )
        order = result.scalars().first()
        if order:
            return order
        return await self.create_cart(session, customer_id, source)

    async def get_order(self, session: AsyncSession, order_id: UUID) -> Order:
        result = await session.execute(
            select(Order)
            .options(
                selectinload(Order.items).selectinload(OrderItem.event),
                selectinload(Order.items).selectinload(OrderItem.ticket_category),
                selectinload(Order.items).selectinload(OrderItem.event_seat),
                selectinload(Order.payments),
                selectinload(Order.customer),
            )
            .where(Order.id == order_id)
        )
        order = result.scalar_one_or_none()
        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Заказ не найден")
        return order

    async def list_customer_orders(self, session: AsyncSession, customer_id: UUID) -> list[Order]:
        result = await session.execute(
            select(Order)
            .options(
                selectinload(Order.items).selectinload(OrderItem.event),
                selectinload(Order.items).selectinload(OrderItem.ticket_category),
                selectinload(Order.payments),
            )
            .where(Order.customer_id == customer_id)
            .order_by(Order.created_at.desc())
        )
        return list(result.scalars().unique().all())

    async def list_admin_orders(self, session: AsyncSession) -> list[Order]:
        result = await session.execute(
            select(Order)
            .options(
                selectinload(Order.items).selectinload(OrderItem.event),
                selectinload(Order.items).selectinload(OrderItem.ticket_category),
                selectinload(Order.items).selectinload(OrderItem.event_seat),
                selectinload(Order.payments),
                selectinload(Order.customer),
            )
            .order_by(Order.created_at.desc())
        )
        return list(result.scalars().unique().all())

    async def add_item(self, session: AsyncSession, order_id: UUID, payload) -> Order:
        order = await self.get_order(session, order_id)
        if order.status != OrderStatus.CREATED:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Редактировать можно только корзину")

        event_result = await session.execute(select(Event).where(Event.id == payload.event_id))
        event = event_result.scalar_one_or_none()
        if not event:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Мероприятие не найдено")

        category_result = await session.execute(
            select(TicketCategory).where(
                TicketCategory.id == payload.ticket_category_id,
                TicketCategory.event_id == payload.event_id,
                TicketCategory.is_active.is_(True),
            )
        )
        category = category_result.scalar_one_or_none()
        if not category:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Категория билета не найдена")

        if payload.event_seat_id:
            seat_result = await session.execute(
                select(EventSeat).where(
                    EventSeat.id == payload.event_seat_id,
                    EventSeat.event_id == payload.event_id,
                    EventSeat.is_active.is_(True),
                )
            )
            seat = seat_result.scalar_one_or_none()
            if not seat:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Место не найдено")
            if seat.ticket_category_id and seat.ticket_category_id != category.id:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Место относится к другой категории")
            duplicate = any(item.event_seat_id == seat.id for item in order.items)
            if duplicate:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Это место уже в корзине")
            session.add(
                OrderItem(
                    order_id=order.id,
                    event_id=event.id,
                    ticket_category_id=category.id,
                    event_seat_id=seat.id,
                    unit_price=category.price_amount,
                )
            )
        else:
            for _ in range(payload.quantity):
                session.add(
                    OrderItem(
                        order_id=order.id,
                        event_id=event.id,
                        ticket_category_id=category.id,
                        unit_price=category.price_amount,
                    )
                )

        await session.flush()
        await session.refresh(order, attribute_names=["items"])
        recalculate_order_total(order)
        await session.commit()
        return await self.get_order(session, order.id)

    async def checkout_order(self, session: AsyncSession, order_id: UUID) -> tuple[Order, Payment, str]:
        order = await self.get_order(session, order_id)
        if order.status != OrderStatus.CREATED:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Заказ уже переведен в оплату")
        if not order.items:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Корзина пуста")

        now = datetime.now(UTC)
        deadline = now + self.waiting_payment_timeout
        event_ids = {item.event_id for item in order.items}
        events_result = await session.execute(select(Event).where(Event.id.in_(event_ids)))
        events = {event.id: event for event in events_result.scalars().all()}
        for event_id in event_ids:
            event = events.get(event_id)
            if not event:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Мероприятие не найдено")
            if event.status != EventStatus.PUBLISHED:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Мероприятие {event.title} не опубликовано")
            if now < event.sales_start_at or now > event.sales_end_at:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Продажи по {event.title} закрыты")

        seat_item_ids = [item.event_seat_id for item in order.items if item.event_seat_id]
        if seat_item_ids:
            seat_query = (
                select(EventSeat)
                .where(EventSeat.id.in_(seat_item_ids))
                .with_for_update()
            )
            seat_rows = {seat.id: seat for seat in (await session.execute(seat_query)).scalars().all()}
            for item in order.items:
                if item.event_seat_id:
                    seat = seat_rows.get(item.event_seat_id)
                    if not seat or not seat.is_active or seat.status != SeatStatus.FREE:
                        raise HTTPException(
                            status_code=status.HTTP_409_CONFLICT,
                            detail=f"Место уже недоступно: {item.event_seat_id}",
                        )
                    seat.status = SeatStatus.RESERVED
                    seat.reserved_until = deadline

        general_counts = Counter(
            item.ticket_category_id for item in order.items if item.event_seat_id is None
        )
        for category_id, needed_count in general_counts.items():
            category_result = await session.execute(select(TicketCategory).where(TicketCategory.id == category_id))
            category = category_result.scalar_one_or_none()
            if not category or category.stock_total is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Для категории без мест необходимо задать stock_total",
                )

            reserved_count_result = await session.execute(
                select(func.count(OrderItem.id))
                .join(Order, Order.id == OrderItem.order_id)
                .where(
                    OrderItem.ticket_category_id == category_id,
                    OrderItem.event_seat_id.is_(None),
                    Order.status.in_([OrderStatus.WAITING_PAYMENT, OrderStatus.PAYMENT_PROOF_SENT, OrderStatus.PAID, OrderStatus.TICKETS_SENT]),
                    Order.id != order.id,
                )
            )
            reserved_count = int(reserved_count_result.scalar_one())
            available = category.stock_total - reserved_count
            if available < needed_count:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Недостаточно доступных билетов в категории {category.name}",
                )

        recalculate_order_total(order)
        order.status = OrderStatus.WAITING_PAYMENT
        order.payment_deadline_at = deadline

        payment = order.payments[0] if order.payments else None
        if payment is None:
            payment = Payment(
                order_id=order.id,
                method=PaymentMethod.SBP,
                status=PaymentStatus.WAITING_PAYMENT,
                amount=order.total_amount,
                expires_at=deadline,
            )
            session.add(payment)
        else:
            payment.status = PaymentStatus.WAITING_PAYMENT
            payment.amount = order.total_amount
            payment.expires_at = deadline

        await session.commit()
        order = await self.get_order(session, order.id)
        payment = order.payments[0]
        instructions = build_sbp_instructions(order.order_no, f"{order.total_amount:.2f}")
        return order, payment, instructions

    async def cancel_order(self, session: AsyncSession, order_id: UUID, *, reason: str | None = None) -> Order:
        order = await self.get_order(session, order_id)
        if order.status == OrderStatus.TICKETS_SENT:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Нельзя отменить уже выданный заказ")
        if any(item.delivered_at for item in order.items):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Нельзя отменить заказ, по которому уже отправлены отдельные билеты",
            )

        if order.status != OrderStatus.CANCELLED:
            await self._release_order_reservations(session, order)
            order.status = OrderStatus.CANCELLED
            order.cancelled_at = datetime.now(UTC)
            order.note = reason or order.note
            for payment in order.payments:
                if payment.status in [PaymentStatus.WAITING_PAYMENT, PaymentStatus.PROOF_SENT]:
                    payment.status = PaymentStatus.REJECTED
                    payment.rejection_reason = reason or "Отменено менеджером"
            await session.commit()
        return await self.get_order(session, order.id)

    async def _release_order_reservations(self, session: AsyncSession, order: Order) -> None:
        seat_ids = [item.event_seat_id for item in order.items if item.event_seat_id]
        if seat_ids:
            result = await session.execute(select(EventSeat).where(EventSeat.id.in_(seat_ids)).with_for_update())
            seats = result.scalars().all()
            for seat in seats:
                if seat.status in [SeatStatus.RESERVED, SeatStatus.SOLD]:
                    seat.status = SeatStatus.FREE
                    seat.reserved_until = None

    async def expire_waiting_orders(self, session: AsyncSession) -> int:
        now = datetime.now(UTC)
        result = await session.execute(
            select(Order)
            .options(selectinload(Order.items), selectinload(Order.payments))
            .where(
                Order.status == OrderStatus.WAITING_PAYMENT,
                Order.payment_deadline_at.is_not(None),
                Order.payment_deadline_at < now,
            )
        )
        orders = list(result.scalars().unique().all())
        for order in orders:
            await self._release_order_reservations(session, order)
            order.status = OrderStatus.CANCELLED
            order.cancelled_at = now
            order.note = "Резерв истек"
            for payment in order.payments:
                if payment.status == PaymentStatus.WAITING_PAYMENT:
                    payment.status = PaymentStatus.EXPIRED
        if orders:
            await session.commit()
        return len(orders)


order_service = OrderService()
