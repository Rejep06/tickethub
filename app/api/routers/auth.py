from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_staff_user
from app.core.database import get_db
from app.models.staff import StaffUser
from app.schemas.auth import LoginRequest, MeResponse, RefreshRequest, TokenPairResponse
from app.services.auth_service import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenPairResponse)
async def login(payload: LoginRequest, response: Response, session: AsyncSession = Depends(get_db)) -> TokenPairResponse:
    _, access_token, refresh_token = await auth_service.authenticate(session, payload.email, payload.password)
    response.set_cookie("access_token", access_token, httponly=True, samesite="lax")
    response.set_cookie("refresh_token", refresh_token, httponly=True, samesite="lax")
    return TokenPairResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/refresh", response_model=TokenPairResponse)
async def refresh(payload: RefreshRequest, response: Response, session: AsyncSession = Depends(get_db)) -> TokenPairResponse:
    _, access_token, refresh_token = await auth_service.refresh(session, payload.refresh_token)
    response.set_cookie("access_token", access_token, httponly=True, samesite="lax")
    response.set_cookie("refresh_token", refresh_token, httponly=True, samesite="lax")
    return TokenPairResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/logout")
async def logout(
    payload: RefreshRequest,
    response: Response,
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
) -> dict[str, str]:
    await auth_service.revoke_refresh(session, payload.refresh_token)
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return {"detail": "Выход выполнен"}


@router.get("/me", response_model=MeResponse)
async def me(user: StaffUser = Depends(get_current_staff_user)) -> MeResponse:
    return MeResponse(user=user, server_time=datetime.now(UTC))
