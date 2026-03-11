from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr

from app.core.enums import StaffRole
from app.schemas.common import ORMModel


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenPairResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class StaffUserRead(ORMModel):
    id: UUID
    email: EmailStr
    full_name: str
    role: StaffRole
    is_active: bool


class MeResponse(BaseModel):
    user: StaffUserRead
    server_time: datetime
