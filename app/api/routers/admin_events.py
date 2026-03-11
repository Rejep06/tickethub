from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_staff_user
from app.core.database import get_db
from app.core.enums import StaffRole
from app.models.staff import StaffUser
from app.schemas.event import (
    EventCreate,
    EventRead,
    EventSeatRead,
    EventUpdate,
    SeatMapImportRequest,
    SeatMapVersionRead,
    TicketCategoryCreate,
    TicketCategoryRead,
    TicketCategoryUpdate,
)
from app.services.event_service import event_service

router = APIRouter(prefix="/admin/events", tags=["admin-events"])


@router.get("", response_model=list[EventRead])
async def list_events(
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
) -> list[EventRead]:
    return await event_service.list_admin_events(session)


@router.post("", response_model=EventRead)
async def create_event(
    payload: EventCreate,
    session: AsyncSession = Depends(get_db),
    user: StaffUser = Depends(get_current_staff_user),
) -> EventRead:
    return await event_service.create_event(session, payload, user.id)


@router.get("/{event_id}", response_model=EventRead)
async def get_event(
    event_id: UUID,
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
) -> EventRead:
    return await event_service.get_event(session, event_id)


@router.patch("/{event_id}", response_model=EventRead)
async def update_event(
    event_id: UUID,
    payload: EventUpdate,
    session: AsyncSession = Depends(get_db),
    user: StaffUser = Depends(get_current_staff_user),
) -> EventRead:
    return await event_service.update_event(session, event_id, payload, user.id)


@router.post("/{event_id}/categories", response_model=TicketCategoryRead)
async def create_category(
    event_id: UUID,
    payload: TicketCategoryCreate,
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
) -> TicketCategoryRead:
    return await event_service.create_category(session, event_id, payload)


@router.patch("/categories/{category_id}", response_model=TicketCategoryRead)
async def update_category(
    category_id: UUID,
    payload: TicketCategoryUpdate,
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
) -> TicketCategoryRead:
    return await event_service.update_category(session, category_id, payload)


@router.post("/{event_id}/seat-map/import", response_model=SeatMapVersionRead)
async def import_seat_map(
    event_id: UUID,
    payload: SeatMapImportRequest,
    session: AsyncSession = Depends(get_db),
    user: StaffUser = Depends(get_current_staff_user),
) -> SeatMapVersionRead:
    return await event_service.import_seat_map(session, event_id, payload, user.id)


@router.get("/{event_id}/seats", response_model=list[EventSeatRead])
async def list_seats(
    event_id: UUID,
    session: AsyncSession = Depends(get_db),
    _: StaffUser = Depends(get_current_staff_user),
) -> list[EventSeatRead]:
    return await event_service.list_active_seats(session, event_id)
