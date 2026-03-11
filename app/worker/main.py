from __future__ import annotations

import asyncio
import logging

from app.core.database import AsyncSessionFactory
from app.core.logging import setup_logging
from app.services.order_service import order_service


async def worker_loop() -> None:
    setup_logging()
    while True:
        async with AsyncSessionFactory() as session:
            expired = await order_service.expire_waiting_orders(session)
            if expired:
                logging.info("Expired orders released: %s", expired)
        await asyncio.sleep(30)


if __name__ == "__main__":
    asyncio.run(worker_loop())
