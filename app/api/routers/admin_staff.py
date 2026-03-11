from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_staff_user
from app.auth.security import hash_password
from app.core.database import get_db
from app.core.enums import StaffRole
from app.models.staff import StaffUser
from app.schemas.staff import StaffCreateRequest, StaffRead, StaffUpdateRequest

router = APIRouter(prefix="/admin/staff", tags=["admin-staff"])


def _assert_admin(user: StaffUser) -> None:
    if user.role != StaffRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Доступно только admin")


@router.get("", response_model=list[StaffRead])
async def list_staff(
    session: AsyncSession = Depends(get_db),
    user: StaffUser = Depends(get_current_staff_user),
) -> list[StaffRead]:
    _assert_admin(user)
    result = await session.execute(select(StaffUser).order_by(StaffUser.created_at.desc()))
    return list(result.scalars().all())


@router.post("", response_model=StaffRead)
async def create_staff(
    payload: StaffCreateRequest,
    session: AsyncSession = Depends(get_db),
    user: StaffUser = Depends(get_current_staff_user),
) -> StaffRead:
    _assert_admin(user)
    existing = await session.execute(select(StaffUser).where(StaffUser.email == payload.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Пользователь уже существует")
    staff = StaffUser(
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
        is_active=True,
    )
    session.add(staff)
    await session.commit()
    await session.refresh(staff)
    return staff


@router.patch("/{staff_id}", response_model=StaffRead)
async def update_staff(
    staff_id: UUID,
    payload: StaffUpdateRequest,
    session: AsyncSession = Depends(get_db),
    user: StaffUser = Depends(get_current_staff_user),
) -> StaffRead:
    _assert_admin(user)
    result = await session.execute(select(StaffUser).where(StaffUser.id == staff_id))
    staff = result.scalar_one_or_none()
    if not staff:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(staff, field, value)
    await session.commit()
    await session.refresh(staff)
    return staff
