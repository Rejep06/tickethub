import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import get_settings


async def main() -> None:
    settings = get_settings()
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    for _ in range(60):
        try:
            async with engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
                await engine.dispose()
                return
        except Exception:
            await asyncio.sleep(2)
    raise RuntimeError("PostgreSQL не стал доступен вовремя")


if __name__ == "__main__":
    asyncio.run(main())
