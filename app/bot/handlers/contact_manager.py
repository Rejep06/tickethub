from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.core.config import get_settings

router = Router()
settings = get_settings()


@router.message(Command("contact_manager"))
async def cmd_contact_manager(message: Message) -> None:
    await message.answer(settings.manager_contact_text)
