from __future__ import annotations

from datetime import UTC, datetime

from aiogram.types import User
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.customers import Customer


class CustomerService:
    async def get_or_create_from_telegram(
        self,
        session: AsyncSession,
        *,
        telegram_user: User,
        chat_id: int | None,
    ) -> Customer:
        result = await session.execute(select(Customer).where(Customer.telegram_user_id == telegram_user.id))
        customer = result.scalar_one_or_none()

        if not customer:
            customer = Customer(
                telegram_user_id=telegram_user.id,
                telegram_chat_id=chat_id,
                username=telegram_user.username,
                first_name=telegram_user.first_name,
                last_name=telegram_user.last_name,
                last_seen_at=datetime.now(UTC),
            )
            session.add(customer)
        else:
            customer.telegram_chat_id = chat_id
            customer.username = telegram_user.username
            customer.first_name = telegram_user.first_name
            customer.last_name = telegram_user.last_name
            customer.last_seen_at = datetime.now(UTC)

        await session.commit()
        await session.refresh(customer)
        return customer


customer_service = CustomerService()
