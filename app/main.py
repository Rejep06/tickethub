from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app.api.routers import (
    admin_deliveries,
    admin_events,
    admin_exports,
    admin_files,
    admin_orders,
    admin_pages,
    admin_payments,
    admin_reports,
    admin_staff,
    auth,
    public_events,
)
from app.core.config import get_settings
from app.core.database import AsyncSessionFactory
from app.core.logging import setup_logging
from app.services.auth_service import auth_service

settings = get_settings()
setup_logging()


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with AsyncSessionFactory() as session:
        await auth_service.ensure_initial_admin(
            session,
            email=settings.initial_admin_email,
            password=settings.initial_admin_password,
            full_name=settings.initial_admin_full_name,
        )
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)


@app.get("/", include_in_schema=False)
async def root() -> RedirectResponse:
    return RedirectResponse(url="/admin")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(auth.router, prefix=settings.api_v1_prefix)
app.include_router(public_events.router, prefix=settings.api_v1_prefix)
app.include_router(admin_events.router, prefix=settings.api_v1_prefix)
app.include_router(admin_orders.router, prefix=settings.api_v1_prefix)
app.include_router(admin_payments.router, prefix=settings.api_v1_prefix)
app.include_router(admin_deliveries.router, prefix=settings.api_v1_prefix)
app.include_router(admin_reports.router, prefix=settings.api_v1_prefix)
app.include_router(admin_staff.router, prefix=settings.api_v1_prefix)
app.include_router(admin_exports.router, prefix=settings.api_v1_prefix)
app.include_router(admin_files.router, prefix=settings.api_v1_prefix)
app.include_router(admin_pages.router)
