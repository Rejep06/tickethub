from __future__ import annotations

from decimal import Decimal

from app.models.orders import Order


def recalculate_order_total(order: Order) -> Decimal:
    total = sum((item.unit_price for item in order.items), Decimal("0"))
    order.total_amount = total
    return total
