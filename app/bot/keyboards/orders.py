from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.enums import OrderStatus
from app.models.orders import Order


def orders_keyboard(orders: list[Order]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for order in orders:
        text = f"Заказ №{order.order_no} — {order.status.value}"
        rows.append([InlineKeyboardButton(text=text, callback_data=f"order:{order.id}")])
    return InlineKeyboardMarkup(
        inline_keyboard=rows or [[InlineKeyboardButton(text="Заказов нет", callback_data="noop")]]
    )


def order_actions_keyboard(order: Order, payment_id: str | None = None) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if order.status == OrderStatus.CREATED:
        rows.append([InlineKeyboardButton(text="Перейти к оплате", callback_data=f"checkout:{order.id}")])
    if order.status == OrderStatus.WAITING_PAYMENT and payment_id:
        rows.append([InlineKeyboardButton(text="Отправить чек", callback_data=f"proof:{payment_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows or [[InlineKeyboardButton(text="Обновить", callback_data=f"order:{order.id}")]])
