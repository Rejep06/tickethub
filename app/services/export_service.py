from __future__ import annotations

import io
from datetime import UTC, datetime

from openpyxl import Workbook
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.enums import FileKind, OrderStatus, SeatStatus
from app.models.events import Event, EventSeat, TicketCategory
from app.models.files import FileRecord
from app.models.orders import Order, OrderItem, OrderItemDelivery
from app.models.payments import Payment
from app.services.file_service import file_service


class ExportService:
    async def export_orders(self, session: AsyncSession) -> FileRecord:
        result = await session.execute(
            select(Order)
            .options(selectinload(Order.customer), selectinload(Order.items))
            .order_by(Order.created_at.desc())
        )
        orders = result.scalars().unique().all()

        wb = Workbook()
        ws = wb.active
        ws.title = "Orders"
        ws.append(["Order No", "Status", "Customer", "Total", "Items", "Created At", "Paid At"])
        for order in orders:
            customer_name = " ".join(filter(None, [order.customer.first_name, order.customer.last_name])).strip()
            ws.append(
                [
                    order.order_no,
                    order.status.value,
                    customer_name or order.customer.username or str(order.customer.telegram_user_id),
                    float(order.total_amount),
                    len(order.items),
                    order.created_at.isoformat(),
                    order.paid_at.isoformat() if order.paid_at else "",
                ]
            )
        return await self._workbook_to_file(session, wb, "orders_export.xlsx")

    async def export_payments(self, session: AsyncSession) -> FileRecord:
        result = await session.execute(select(Payment).options(selectinload(Payment.order)).order_by(Payment.created_at.desc()))
        payments = result.scalars().all()

        wb = Workbook()
        ws = wb.active
        ws.title = "Payments"
        ws.append(["Payment ID", "Order No", "Status", "Amount", "Created At", "Confirmed At", "Reason"])
        for payment in payments:
            ws.append(
                [
                    str(payment.id),
                    payment.order.order_no,
                    payment.status.value,
                    float(payment.amount),
                    payment.created_at.isoformat(),
                    payment.confirmed_at.isoformat() if payment.confirmed_at else "",
                    payment.rejection_reason or "",
                ]
            )
        return await self._workbook_to_file(session, wb, "payments_export.xlsx")

    async def export_deliveries(self, session: AsyncSession) -> FileRecord:
        result = await session.execute(
            select(OrderItemDelivery)
            .options(selectinload(OrderItemDelivery.order_item).selectinload(OrderItem.order))
            .order_by(OrderItemDelivery.created_at.desc())
        )
        deliveries = result.scalars().all()

        wb = Workbook()
        ws = wb.active
        ws.title = "Deliveries"
        ws.append(["Delivery ID", "Order No", "Channel", "Status", "Recipient", "Sent At"])
        for delivery in deliveries:
            recipient = delivery.recipient_email or delivery.recipient_telegram_chat_id or ""
            ws.append(
                [
                    str(delivery.id),
                    delivery.order_item.order.order_no,
                    delivery.channel.value,
                    delivery.status,
                    str(recipient),
                    delivery.sent_at.isoformat() if delivery.sent_at else "",
                ]
            )
        return await self._workbook_to_file(session, wb, "deliveries_export.xlsx")

    async def export_inventory(self, session: AsyncSession) -> FileRecord:
        wb = Workbook()
        ws = wb.active
        ws.title = "Inventory"
        ws.append(["Event", "Category", "Stock Total", "Reserved/Paid", "Remaining"])

        categories_result = await session.execute(
            select(TicketCategory, Event.title)
            .join(Event, Event.id == TicketCategory.event_id)
            .order_by(Event.starts_at, TicketCategory.sort_order, TicketCategory.name)
        )
        for category, event_title in categories_result.all():
            if category.stock_total is None:
                continue
            reserved_count_result = await session.execute(
                select(func.count(OrderItem.id))
                .join(Order, Order.id == OrderItem.order_id)
                .where(
                    OrderItem.ticket_category_id == category.id,
                    OrderItem.event_seat_id.is_(None),
                    Order.status.in_(
                        [
                            OrderStatus.WAITING_PAYMENT,
                            OrderStatus.PAYMENT_PROOF_SENT,
                            OrderStatus.PAID,
                            OrderStatus.TICKETS_SENT,
                        ]
                    ),
                )
            )
            reserved_count = int(reserved_count_result.scalar_one() or 0)
            remaining = category.stock_total - reserved_count
            ws.append([event_title, category.name, category.stock_total, reserved_count, remaining])

        ws2 = wb.create_sheet("SeatInventory")
        ws2.append(["Event", "Free Seats", "Reserved Seats", "Sold Seats"])
        seat_rows = await session.execute(
            select(
                Event.title,
                func.sum(case((EventSeat.status == SeatStatus.FREE, 1), else_=0)),
                func.sum(case((EventSeat.status == SeatStatus.RESERVED, 1), else_=0)),
                func.sum(case((EventSeat.status == SeatStatus.SOLD, 1), else_=0)),
            )
            .join(EventSeat, EventSeat.event_id == Event.id)
            .where(EventSeat.is_active.is_(True))
            .group_by(Event.title)
            .order_by(Event.title)
        )
        for row in seat_rows.all():
            ws2.append([row[0], int(row[1] or 0), int(row[2] or 0), int(row[3] or 0)])

        return await self._workbook_to_file(session, wb, "inventory_export.xlsx")

    async def _workbook_to_file(self, session: AsyncSession, wb: Workbook, filename: str) -> FileRecord:
        stream = io.BytesIO()
        wb.save(stream)
        stream.seek(0)
        file_record = await file_service.save_bytes(
            session,
            stream.getvalue(),
            original_name=filename,
            mime_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            kind=FileKind.EXPORT,
        )
        await session.commit()
        return file_record


export_service = ExportService()
