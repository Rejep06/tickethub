from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionFactory
from app.services.customer_service import customer_service

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    async with AsyncSessionFactory() as session:
        await customer_service.get_or_create_from_telegram(
            session,
            telegram_user=message.from_user,
            chat_id=message.chat.id,
        )
    await message.answer(
        "Добро пожаловать!\n"
        "Команды:\n"
        "/events — список мероприятий\n"
        "/my_orders — мои заказы\n"
        "/contact_manager — связаться с менеджером"
    )
