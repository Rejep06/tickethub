from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.models.events import Event, EventSeat, TicketCategory


def events_keyboard(events: list[Event]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"{event.title} — {event.starts_at:%d.%m %H:%M}", callback_data=f"event:{event.id}")]
            for event in events
        ]
        or [[InlineKeyboardButton(text="Нет опубликованных мероприятий", callback_data="noop")]]
    )


def categories_keyboard(categories: list[TicketCategory], order_id: str | None = None) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for category in categories:
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{category.name} — {category.price_amount} RUB",
                    callback_data=f"category:{category.id.hex}",
                )
            ]
        )
    if order_id:
        rows.append([InlineKeyboardButton(text="Перейти к оплате", callback_data=f"checkout:{order_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def quantity_keyboard(category_id: str, order_id: str) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=str(quantity), callback_data=f"addqty:{category_id}:{quantity}")]
        for quantity in range(1, 6)
    ]
    rows.append([InlineKeyboardButton(text="Перейти к оплате", callback_data=f"checkout:{order_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def seats_keyboard(seats: list[EventSeat], order_id: str) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for seat in seats[:30]:
        label = seat.seat_label or seat.seat_code
        rows.append([InlineKeyboardButton(text=label, callback_data=f"seat:{seat.id.hex}")])
    rows.append([InlineKeyboardButton(text="Перейти к оплате", callback_data=f"checkout:{order_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
