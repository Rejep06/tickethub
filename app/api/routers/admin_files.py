from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_staff_user
from app.core.database import get_db
from app.models.files import FileRecord
from app.models.staff import StaffUser
from app.services.file_service import file_service

router = APIRouter(prefix="/admin/files", tags=["admin-files"])


@router.get("/{file_id}")
async def download_file(
    file_id: UUID,
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
):
    result = await session.execute(select(FileRecord).where(FileRecord.id == file_id))
    file_record = result.scalar_one_or_none()
    if not file_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Файл не найден")
    return FileResponse(file_service.absolute_path(file_record.storage_path), filename=file_record.original_name)
