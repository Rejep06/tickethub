from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_staff_user
from app.core.database import get_db
from app.models.staff import StaffUser
from app.services.export_service import export_service
from app.services.file_service import file_service

router = APIRouter(prefix="/admin/exports", tags=["admin-exports"])


@router.get("/orders")
async def export_orders(
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
):
    file_record = await export_service.export_orders(session)
    return FileResponse(file_service.absolute_path(file_record.storage_path), filename=file_record.original_name)


@router.get("/payments")
async def export_payments(
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
):
    file_record = await export_service.export_payments(session)
    return FileResponse(file_service.absolute_path(file_record.storage_path), filename=file_record.original_name)


@router.get("/deliveries")
async def export_deliveries(
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
):
    file_record = await export_service.export_deliveries(session)
    return FileResponse(file_service.absolute_path(file_record.storage_path), filename=file_record.original_name)


@router.get("/inventory")
async def export_inventory(
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
):
    file_record = await export_service.export_inventory(session)
    return FileResponse(file_service.absolute_path(file_record.storage_path), filename=file_record.original_name)
