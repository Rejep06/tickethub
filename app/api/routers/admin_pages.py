from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_staff_user
from app.core.database import get_db
from app.models.staff import StaffUser
from app.services.auth_service import auth_service
from app.services.order_service import order_service
from app.services.event_service import event_service
from app.services.report_service import report_service

templates = Jinja2Templates(directory="app/templates")
router = APIRouter(tags=["admin-pages"])


@router.get("/admin/login", response_class=HTMLResponse)
async def admin_login_page(request: Request):
    return templates.TemplateResponse("admin/login.html", {"request": request, "error": None})


@router.post("/admin/login", response_class=HTMLResponse)
async def admin_login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    session: AsyncSession = Depends(get_db),
):
    try:
        _, access_token, refresh_token = await auth_service.authenticate(session, email, password)
    except Exception:
        return templates.TemplateResponse(
            "admin/login.html",
            {"request": request, "error": "Неверный логин или пароль"},
            status_code=400,
        )
    response = RedirectResponse("/admin", status_code=302)
    response.set_cookie("access_token", access_token, httponly=True, samesite="lax")
    response.set_cookie("refresh_token", refresh_token, httponly=True, samesite="lax")
    return response


@router.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(
    request: Request,
    session: AsyncSession = Depends(get_db),
    user: StaffUser = Depends(get_current_staff_user),
):
    summary = await report_service.dashboard_summary(session)
    return templates.TemplateResponse(
        "admin/dashboard.html",
        {"request": request, "user": user, "summary": summary, "server_time": datetime.now(UTC)},
    )


@router.get("/admin/events", response_class=HTMLResponse)
async def admin_events_page(
    request: Request,
    session: AsyncSession = Depends(get_db),
    user: StaffUser = Depends(get_current_staff_user),
):
    events = await event_service.list_admin_events(session)
    return templates.TemplateResponse("admin/events.html", {"request": request, "user": user, "events": events})


@router.get("/admin/orders", response_class=HTMLResponse)
async def admin_orders_page(
    request: Request,
    session: AsyncSession = Depends(get_db),
    user: StaffUser = Depends(get_current_staff_user),
):
    orders = await order_service.list_admin_orders(session)
    return templates.TemplateResponse("admin/orders.html", {"request": request, "user": user, "orders": orders})
