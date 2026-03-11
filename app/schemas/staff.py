from uuid import UUID

from pydantic import BaseModel, EmailStr

from app.core.enums import StaffRole
from app.schemas.common import ORMModel


class StaffCreateRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: StaffRole


class StaffUpdateRequest(BaseModel):
    full_name: str | None = None
    role: StaffRole | None = None
    is_active: bool | None = None
    telegram_chat_id: int | None = None


class StaffRead(ORMModel):
    id: UUID
    email: EmailStr
    full_name: str
    role: StaffRole
    is_active: bool
    telegram_chat_id: int | None
