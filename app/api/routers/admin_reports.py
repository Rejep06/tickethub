from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_staff_user
from app.core.database import get_db
from app.models.staff import StaffUser
from app.schemas.report import DashboardSummary, EventSalesMetric
from app.services.report_service import report_service

router = APIRouter(prefix="/admin/reports", tags=["admin-reports"])


@router.get("/summary", response_model=DashboardSummary)
async def dashboard_summary(
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
) -> DashboardSummary:
    return await report_service.dashboard_summary(session)


@router.get("/sales-by-event", response_model=list[EventSalesMetric])
async def sales_by_event(
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
) -> list[EventSalesMetric]:
    return await report_service.sales_by_event(session)
