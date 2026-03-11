from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.event import EventRead, EventSeatRead, PublicEventCard
from app.services.event_service import event_service

router = APIRouter(prefix="/public/events", tags=["public-events"])


@router.get("", response_model=list[PublicEventCard])
async def list_public_events(session: AsyncSession = Depends(get_db)) -> list[PublicEventCard]:
    events = await event_service.list_public_events(session)
    return [
        PublicEventCard(
            id=event.id,
            title=event.title,
            starts_at=event.starts_at,
            city=event.city,
            venue_name=event.venue_name,
            has_seat_map=event.has_seat_map,
        )
        for event in events
    ]


@router.get("/{event_id}", response_model=EventRead)
async def get_public_event(event_id: UUID, session: AsyncSession = Depends(get_db)) -> EventRead:
    return await event_service.get_event(session, event_id)


@router.get("/{event_id}/seats", response_model=list[EventSeatRead])
async def list_public_event_seats(event_id: UUID, session: AsyncSession = Depends(get_db)) -> list[EventSeatRead]:
    return await event_service.list_active_seats(session, event_id)
