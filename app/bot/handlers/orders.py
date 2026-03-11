from __future__ import annotations

import io
from uuid import UUID

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Document, Message, PhotoSize

from app.bot.keyboards.orders import order_actions_keyboard, orders_keyboard
from app.bot.services.rendering import render_order
from app.bot.states import PaymentProofStates
from app.core.database import AsyncSessionFactory
from app.core.enums import OrderSource
from app.services.customer_service import customer_service
from app.services.order_service import order_service
from app.services.payment_service import payment_service

router = Router()


@router.message(Command("my_orders"))
async def cmd_my_orders(message: Message) -> None:
    async with AsyncSessionFactory() as session:
        customer = await customer_service.get_or_create_from_telegram(
            session,
            telegram_user=message.from_user,
            chat_id=message.chat.id,
        )
        orders = await order_service.list_customer_orders(session, customer.id)
    await message.answer("Ваши заказы:", reply_markup=orders_keyboard(orders))


@router.callback_query(F.data.startswith("order:"))
async def show_order(callback: CallbackQuery) -> None:
    _, order_id_raw = callback.data.split(":")
    async with AsyncSessionFactory() as session:
        order = await order_service.get_order(session, UUID(order_id_raw))
        payment_id = str(order.payments[0].id) if order.payments else None
    await callback.message.answer(render_order(order), reply_markup=order_actions_keyboard(order, payment_id))
    await callback.answer()


@router.callback_query(F.data.startswith("checkout:"))
async def checkout_order(callback: CallbackQuery) -> None:
    _, order_id_raw = callback.data.split(":")
    async with AsyncSessionFactory() as session:
        order, payment, instructions = await order_service.checkout_order(session, UUID(order_id_raw))
    await callback.message.answer(
        render_order(order) + "\n\n" + instructions,
        reply_markup=order_actions_keyboard(order, str(payment.id)),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("proof:"))
async def request_proof(callback: CallbackQuery, state: FSMContext) -> None:
    _, payment_id_raw = callback.data.split(":")
    await state.set_state(PaymentProofStates.waiting_for_proof)
    await state.update_data(payment_id=payment_id_raw)
    await callback.message.answer("Отправьте скриншот оплаты или PDF-файл чека одним сообщением.")
    await callback.answer()


async def _download_document(bot: Bot, document: Document) -> tuple[bytes, str, str | None]:
    stream = io.BytesIO()
    await bot.download(document, destination=stream)
    return stream.getvalue(), document.file_name or "proof.bin", document.mime_type


async def _download_photo(bot: Bot, photo: PhotoSize) -> tuple[bytes, str, str | None]:
    stream = io.BytesIO()
    await bot.download(photo, destination=stream)
    return stream.getvalue(), "proof.jpg", "image/jpeg"


@router.message(PaymentProofStates.waiting_for_proof, F.document)
async def upload_document_proof(message: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    payment_id = UUID(data["payment_id"])

    async with AsyncSessionFactory() as session:
        customer = await customer_service.get_or_create_from_telegram(
            session,
            telegram_user=message.from_user,
            chat_id=message.chat.id,
        )
        content, file_name, mime_type = await _download_document(bot, message.document)
        payment = await payment_service.attach_proof_from_bytes(
            session,
            payment_id=payment_id,
            content=content,
            original_name=file_name,
            mime_type=mime_type,
            customer_id=customer.id,
        )
    await state.clear()
    await message.answer(f"Чек получен. Статус платежа: {payment.status.value}. Менеджер проверит оплату.")


@router.message(PaymentProofStates.waiting_for_proof, F.photo)
async def upload_photo_proof(message: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    payment_id = UUID(data["payment_id"])
    photo = message.photo[-1]

    async with AsyncSessionFactory() as session:
        customer = await customer_service.get_or_create_from_telegram(
            session,
            telegram_user=message.from_user,
            chat_id=message.chat.id,
        )
        content, file_name, mime_type = await _download_photo(bot, photo)
        payment = await payment_service.attach_proof_from_bytes(
            session,
            payment_id=payment_id,
            content=content,
            original_name=file_name,
            mime_type=mime_type,
            customer_id=customer.id,
        )
    await state.clear()
    await message.answer(f"Чек получен. Статус платежа: {payment.status.value}. Менеджер проверит оплату.")
