from __future__ import annotations

from decimal import Decimal

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import OrderStatus, SeatStatus
from app.models.events import Event, EventSeat, TicketCategory
from app.models.orders import Order, OrderItem
from app.schemas.report import DashboardSummary, EventSalesMetric


class ReportService:
    async def dashboard_summary(self, session: AsyncSession) -> DashboardSummary:
        sold_statuses = [OrderStatus.PAID, OrderStatus.TICKETS_SENT]
        reservation_statuses = [OrderStatus.WAITING_PAYMENT, OrderStatus.PAYMENT_PROOF_SENT, OrderStatus.PAID, OrderStatus.TICKETS_SENT]

        sold_tickets_result = await session.execute(
            select(func.count(OrderItem.id))
            .join(Order, Order.id == OrderItem.order_id)
            .where(Order.status.in_(sold_statuses))
        )
        sold_tickets = int(sold_tickets_result.scalar_one() or 0)

        revenue_result = await session.execute(
            select(func.coalesce(func.sum(Order.total_amount), 0))
            .where(Order.status.in_(sold_statuses))
        )
        revenue = Decimal(revenue_result.scalar_one() or 0)

        free_seats_result = await session.execute(
            select(func.count(EventSeat.id)).where(EventSeat.is_active.is_(True), EventSeat.status == SeatStatus.FREE)
        )
        free_seats = int(free_seats_result.scalar_one() or 0)

        category_remaining_result = await session.execute(
            select(
                func.coalesce(
                    func.sum(
                        case(
                            (
                                TicketCategory.stock_total.is_not(None),
                                TicketCategory.stock_total
                                - (
                                    select(func.count(OrderItem.id))
                                    .join(Order, Order.id == OrderItem.order_id)
                                    .where(
                                        OrderItem.ticket_category_id == TicketCategory.id,
                                        OrderItem.event_seat_id.is_(None),
                                        Order.status.in_(reservation_statuses),
                                    )
                                    .correlate(TicketCategory)
                                    .scalar_subquery()
                                ),
                            ),
                            else_=0,
                        )
                    ),
                    0,
                )
            )
        )
        category_remaining = int(category_remaining_result.scalar_one() or 0)

        total_orders_result = await session.execute(select(func.count(Order.id)))
        total_orders = int(total_orders_result.scalar_one() or 0)

        return DashboardSummary(
            sold_tickets=sold_tickets,
            revenue=revenue,
            remaining_tickets=free_seats + category_remaining,
            total_orders=total_orders,
        )

    async def sales_by_event(self, session: AsyncSession) -> list[EventSalesMetric]:
        result = await session.execute(
            select(
                Event.id,
                Event.title,
                func.count(OrderItem.id).label("sold_tickets"),
                func.coalesce(func.sum(OrderItem.unit_price), 0).label("revenue"),
            )
            .join(OrderItem, OrderItem.event_id == Event.id)
            .join(Order, Order.id == OrderItem.order_id)
            .where(Order.status.in_([OrderStatus.PAID, OrderStatus.TICKETS_SENT]))
            .group_by(Event.id, Event.title)
            .order_by(func.count(OrderItem.id).desc(), Event.starts_at.asc())
        )
        return [
            EventSalesMetric(
                event_id=row.id,
                event_title=row.title,
                sold_tickets=int(row.sold_tickets),
                revenue=Decimal(row.revenue or 0),
            )
            for row in result.all()
        ]


report_service = ReportService()
