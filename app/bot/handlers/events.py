from __future__ import annotations

from uuid import UUID

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select

from app.bot.keyboards.events import categories_keyboard, events_keyboard, quantity_keyboard, seats_keyboard
from app.core.database import AsyncSessionFactory
from app.core.enums import OrderSource, SeatStatus
from app.models.events import Event, EventSeat, TicketCategory
from app.schemas.order import CartItemAddRequest
from app.services.customer_service import customer_service
from app.services.event_service import event_service
from app.services.order_service import order_service

router = Router()


@router.message(Command("events"))
async def cmd_events(message: Message) -> None:
    async with AsyncSessionFactory() as session:
        await customer_service.get_or_create_from_telegram(
            session,
            telegram_user=message.from_user,
            chat_id=message.chat.id,
        )
        events = await event_service.list_public_events(session)
    await message.answer("Доступные мероприятия:", reply_markup=events_keyboard(events))


@router.callback_query(F.data.startswith("event:"))
async def open_event(callback: CallbackQuery) -> None:
    _, event_id_raw = callback.data.split(":")
    event_id = UUID(event_id_raw)

    async with AsyncSessionFactory() as session:
        customer = await customer_service.get_or_create_from_telegram(
            session,
            telegram_user=callback.from_user,
            chat_id=callback.message.chat.id if callback.message else None,
        )
        order = await order_service.get_or_create_open_cart(session, customer.id, OrderSource.BOT)
        event = await event_service.get_event(session, event_id)

    text = (
        f"{event.title}\n"
        f"Дата: {event.starts_at:%d.%m.%Y %H:%M}\n"
        f"Площадка: {event.venue_name or '-'}\n"
        f"{event.description or ''}\n\n"
        "Выберите категорию:"
    )
    await callback.message.answer(
        text,
        reply_markup=categories_keyboard(event.categories, str(order.id)),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("category:"))
async def choose_category(callback: CallbackQuery) -> None:
    _, category_id_raw = callback.data.split(":")
    category_id = UUID(hex=category_id_raw)

    async with AsyncSessionFactory() as session:
        customer = await customer_service.get_or_create_from_telegram(
            session,
            telegram_user=callback.from_user,
            chat_id=callback.message.chat.id if callback.message else None,
        )
        order = await order_service.get_or_create_open_cart(session, customer.id, OrderSource.BOT)
        category = await event_service.get_category(session, category_id)
        event = await event_service.get_event(session, category.event_id)

        if event.has_seat_map:
            seat_query = select(EventSeat).where(
                EventSeat.event_id == event.id,
                EventSeat.is_active.is_(True),
                EventSeat.status == SeatStatus.FREE,
            )
            if len(event.categories) == 1:
                seat_query = seat_query.where(
                    (EventSeat.ticket_category_id == category.id) | (EventSeat.ticket_category_id.is_(None))
                )
            else:
                seat_query = seat_query.where(EventSeat.ticket_category_id == category.id)

            seat_result = await session.execute(seat_query)
            seats = list(seat_result.scalars().all())
            await callback.message.answer(
                f"Выберите место для категории {category.name}:",
                reply_markup=seats_keyboard(seats, str(order.id)),
            )
        else:
            await callback.message.answer(
                f"Выберите количество для категории {category.name}:",
                reply_markup=quantity_keyboard(str(category.id.hex), str(order.id.hex)),
            )
    await callback.answer()


@router.callback_query(F.data.startswith("addqty:"))
async def add_general_ticket(callback: CallbackQuery) -> None:
    _, category_id_raw, quantity_raw = callback.data.split(":")
    category_id = UUID(hex=category_id_raw)
    async with AsyncSessionFactory() as session:
        customer = await customer_service.get_or_create_from_telegram(
            session,
            telegram_user=callback.from_user,
            chat_id=callback.message.chat.id if callback.message else None,
        )
        order = await order_service.get_or_create_open_cart(session, customer.id, OrderSource.BOT)
        category = await event_service.get_category(session, category_id)
        payload = CartItemAddRequest(
            event_id=category.event_id,
            ticket_category_id=category.id,
            quantity=int(quantity_raw),
        )
        order = await order_service.add_item(session, order.id, payload)
    await callback.message.answer(
        f"Добавлено в корзину. Сейчас в заказе {len(order.items)} позиций на сумму {order.total_amount} RUB."
    )
    await callback.answer()


@router.callback_query(F.data.startswith("seat:"))
async def add_seat_ticket(callback: CallbackQuery) -> None:
    _, seat_id_raw = callback.data.split(":")
    seat_id = UUID(hex=seat_id_raw)

    async with AsyncSessionFactory() as session:
        customer = await customer_service.get_or_create_from_telegram(
            session,
            telegram_user=callback.from_user,
            chat_id=callback.message.chat.id if callback.message else None,
        )
        order = await order_service.get_or_create_open_cart(session, customer.id, OrderSource.BOT)
        seat_result = await session.execute(select(EventSeat).where(EventSeat.id == seat_id))
        seat = seat_result.scalar_one_or_none()
        if not seat:
            await callback.answer("Место не найдено", show_alert=True)
            return
        category_id = seat.ticket_category_id
        if not category_id:
            event = await event_service.get_event(session, seat.event_id)
            if len(event.categories) == 1:
                category_id = event.categories[0].id
            else:
                await callback.answer("Для места не назначена категория", show_alert=True)
                return
        payload = CartItemAddRequest(
            event_id=seat.event_id,
            ticket_category_id=category_id,
            quantity=1,
            event_seat_id=seat.id,
        )
        order = await order_service.add_item(session, order.id, payload)
    await callback.message.answer(
        f"Место {seat.seat_label or seat.seat_code} добавлено в корзину. "
        f"Позиции: {len(order.items)}, сумма: {order.total_amount} RUB."
    )
    await callback.answer()
