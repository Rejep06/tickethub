from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.core.enums import StaffRole
from app.models.staff import StaffRefreshToken, StaffUser


class AuthService:
    async def authenticate(self, session: AsyncSession, email: str, password: str) -> tuple[StaffUser, str, str]:
        result = await session.execute(select(StaffUser).where(StaffUser.email == email, StaffUser.is_active.is_(True)))
        user = result.scalar_one_or_none()
        if not user or not verify_password(password, user.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверный логин или пароль")

        access_token = create_access_token(str(user.id), {"role": user.role.value})
        refresh_token, token_hash, expires_at = create_refresh_token(str(user.id))

        refresh_entry = StaffRefreshToken(
            staff_user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
            user_agent=None,
            ip_address=None,
            created_at=datetime.now(UTC),
        )
        session.add(refresh_entry)
        await session.commit()
        return user, access_token, refresh_token

    async def refresh(self, session: AsyncSession, refresh_token: str) -> tuple[StaffUser, str, str]:
        try:
            payload = decode_token(refresh_token)
            if payload.get("type") != "refresh":
                raise ValueError("wrong type")
            staff_id = UUID(payload["sub"])
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Недействительный refresh token") from exc

        token_hash = hash_token(refresh_token)
        result = await session.execute(
            select(StaffRefreshToken).where(
                StaffRefreshToken.token_hash == token_hash,
                StaffRefreshToken.revoked_at.is_(None),
            )
        )
        token_record = result.scalar_one_or_none()
        if not token_record or token_record.expires_at < datetime.now(UTC):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token истек")

        user_result = await session.execute(
            select(StaffUser).where(StaffUser.id == staff_id, StaffUser.is_active.is_(True))
        )
        user = user_result.scalar_one_or_none()
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Пользователь не найден")

        token_record.revoked_at = datetime.now(UTC)
        access_token = create_access_token(str(user.id), {"role": user.role.value})
        new_refresh_token, new_hash, expires_at = create_refresh_token(str(user.id))
        session.add(
            StaffRefreshToken(
                staff_user_id=user.id,
                token_hash=new_hash,
                expires_at=expires_at,
                user_agent=None,
                ip_address=None,
                created_at=datetime.now(UTC),
            )
        )
        await session.commit()
        return user, access_token, new_refresh_token

    async def revoke_refresh(self, session: AsyncSession, refresh_token: str) -> None:
        token_hash = hash_token(refresh_token)
        result = await session.execute(select(StaffRefreshToken).where(StaffRefreshToken.token_hash == token_hash))
        token_record = result.scalar_one_or_none()
        if token_record and token_record.revoked_at is None:
            token_record.revoked_at = datetime.now(UTC)
            await session.commit()

    async def ensure_initial_admin(self, session: AsyncSession, email: str, password: str, full_name: str) -> None:
        if not email or not password:
            return
        result = await session.execute(select(StaffUser).where(StaffUser.email == email))
        existing = result.scalar_one_or_none()
        if existing:
            return
        session.add(
            StaffUser(
                email=email,
                password_hash=hash_password(password),
                full_name=full_name,
                role=StaffRole.ADMIN,
                is_active=True,
            )
        )
        await session.commit()


auth_service = AuthService()
