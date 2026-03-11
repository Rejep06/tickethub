from app.models.orders import Order


def render_order(order: Order) -> str:
    lines = [
        f"Заказ №{order.order_no}",
        f"Статус: {order.status.value}",
        f"Сумма: {order.total_amount} RUB",
    ]
    if order.payment_deadline_at:
        lines.append(f"Оплатить до: {order.payment_deadline_at:%d.%m.%Y %H:%M}")
    lines.append("")
    lines.append("Позиции:")
    for index, item in enumerate(order.items, start=1):
        seat = item.event_seat.seat_label if item.event_seat else "без места"
        lines.append(
            f"{index}. {item.event.title} / {item.ticket_category.name} / {seat} / {item.unit_price} RUB"
        )
    return "\n".join(lines)
