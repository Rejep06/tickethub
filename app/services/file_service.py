from __future__ import annotations

import hashlib
import uuid
from pathlib import Path

import aiofiles
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.enums import FileKind
from app.models.files import FileRecord


class FileService:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def save_upload(
        self,
        session: AsyncSession,
        upload: UploadFile,
        *,
        kind: FileKind,
        uploaded_by_staff_user_id: uuid.UUID | None = None,
        uploaded_by_customer_id: uuid.UUID | None = None,
    ) -> FileRecord:
        content = await upload.read()
        return await self.save_bytes(
            session,
            content,
            original_name=upload.filename or "file.bin",
            mime_type=upload.content_type,
            kind=kind,
            uploaded_by_staff_user_id=uploaded_by_staff_user_id,
            uploaded_by_customer_id=uploaded_by_customer_id,
        )

    async def save_bytes(
        self,
        session: AsyncSession,
        content: bytes,
        *,
        original_name: str,
        mime_type: str | None,
        kind: FileKind,
        uploaded_by_staff_user_id: uuid.UUID | None = None,
        uploaded_by_customer_id: uuid.UUID | None = None,
    ) -> FileRecord:
        checksum = hashlib.sha256(content).hexdigest()
        ext = Path(original_name).suffix or ".bin"
        relative_path = Path(kind.value) / f"{uuid.uuid4().hex}{ext}"
        absolute_path = self.settings.storage_dir / relative_path
        absolute_path.parent.mkdir(parents=True, exist_ok=True)

        async with aiofiles.open(absolute_path, "wb") as file_obj:
            await file_obj.write(content)

        file_record = FileRecord(
            kind=kind,
            original_name=original_name,
            storage_path=str(relative_path),
            mime_type=mime_type,
            size_bytes=len(content),
            checksum_sha256=checksum,
            uploaded_by_staff_user_id=uploaded_by_staff_user_id,
            uploaded_by_customer_id=uploaded_by_customer_id,
        )
        session.add(file_record)
        await session.flush()
        return file_record

    def absolute_path(self, relative_path: str) -> Path:
        return self.settings.storage_dir / relative_path


file_service = FileService()
