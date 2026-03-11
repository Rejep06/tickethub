from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.enums import AuditActorType, EventStatus, SeatStatus
from app.models.events import Event, EventSeat, SeatMapVersion, TicketCategory
from app.seats.parser import parse_seat_map
from app.services.audit_service import audit_service


class EventService:
    async def create_event(self, session: AsyncSession, payload, staff_user_id: UUID) -> Event:
        event = Event(
            **payload.model_dump(),
            status=EventStatus.DRAFT,
            created_by_staff_user_id=staff_user_id,
            updated_by_staff_user_id=staff_user_id,
        )
        session.add(event)
        await session.commit()
        await session.refresh(event)
        await audit_service.log(
            session,
            actor_type=AuditActorType.STAFF,
            actor_staff_user_id=str(staff_user_id),
            action="event.created",
            entity_type="event",
            entity_id=str(event.id),
            after_json={"title": event.title},
        )
        await session.commit()
        return event

    async def update_event(self, session: AsyncSession, event_id: UUID, payload, staff_user_id: UUID) -> Event:
        event = await self.get_event(session, event_id)
        before = {"title": event.title, "status": event.status.value}
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(event, field, value)
        event.updated_by_staff_user_id = staff_user_id
        await session.commit()
        await session.refresh(event)
        await audit_service.log(
            session,
            actor_type=AuditActorType.STAFF,
            actor_staff_user_id=str(staff_user_id),
            action="event.updated",
            entity_type="event",
            entity_id=str(event.id),
            before_json=before,
            after_json={"title": event.title, "status": event.status.value},
        )
        await session.commit()
        return event

    async def get_event(self, session: AsyncSession, event_id: UUID) -> Event:
        result = await session.execute(
            select(Event)
            .options(selectinload(Event.categories))
            .where(Event.id == event_id)
        )
        event = result.scalar_one_or_none()
        if not event:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Мероприятие не найдено")
        return event

    async def list_admin_events(self, session: AsyncSession) -> list[Event]:
        result = await session.execute(select(Event).options(selectinload(Event.categories)).order_by(Event.starts_at))
        return list(result.scalars().unique().all())

    async def list_public_events(self, session: AsyncSession) -> list[Event]:
        now = datetime.now(UTC)
        result = await session.execute(
            select(Event)
            .options(selectinload(Event.categories))
            .where(
                Event.status == EventStatus.PUBLISHED,
                Event.sales_start_at <= now,
                Event.sales_end_at >= now,
            )
            .order_by(Event.starts_at)
        )
        return list(result.scalars().unique().all())

    async def create_category(self, session: AsyncSession, event_id: UUID, payload) -> TicketCategory:
        await self.get_event(session, event_id)
        category = TicketCategory(event_id=event_id, **payload.model_dump())
        session.add(category)
        await session.commit()
        await session.refresh(category)
        return category

    async def update_category(self, session: AsyncSession, category_id: UUID, payload) -> TicketCategory:
        result = await session.execute(select(TicketCategory).where(TicketCategory.id == category_id))
        category = result.scalar_one_or_none()
        if not category:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Категория не найдена")
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(category, field, value)
        await session.commit()
        await session.refresh(category)
        return category

    async def get_category(self, session: AsyncSession, category_id: UUID) -> TicketCategory:
        result = await session.execute(select(TicketCategory).where(TicketCategory.id == category_id))
        category = result.scalar_one_or_none()
        if not category:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Категория не найдена")
        return category

    async def import_seat_map(self, session: AsyncSession, event_id: UUID, payload, staff_user_id: UUID) -> SeatMapVersion:
        event = await self.get_event(session, event_id)
        seats = parse_seat_map(payload.mode, payload.data)
        if not seats:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Схема мест не содержит мест")

        codes = [item["seat_code"] for item in seats]
        if len(codes) != len(set(codes)):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="В схеме есть дублирующиеся seat_code")

        non_free_result = await session.execute(
            select(EventSeat).where(
                EventSeat.event_id == event_id,
                EventSeat.status.in_([SeatStatus.RESERVED, SeatStatus.SOLD]),
                EventSeat.is_active.is_(True),
            )
        )
        non_free_active = list(non_free_result.scalars().all())
        required_codes = {seat.seat_code for seat in non_free_active}
        missing_codes = sorted(required_codes - set(codes))
        if missing_codes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Нельзя удалить или изменить уже зарезервированные/проданные места. "
                    f"Отсутствуют seat_code: {', '.join(missing_codes[:10])}"
                ),
            )

        version_result = await session.execute(
            select(func.coalesce(func.max(SeatMapVersion.version), 0)).where(SeatMapVersion.event_id == event_id)
        )
        next_version = int(version_result.scalar_one()) + 1

        current_active_version_result = await session.execute(
            select(SeatMapVersion).where(SeatMapVersion.event_id == event_id, SeatMapVersion.is_active.is_(True))
        )
        current_active_version = current_active_version_result.scalar_one_or_none()
        if current_active_version:
            current_active_version.is_active = False

        free_active_result = await session.execute(
            select(EventSeat).where(
                EventSeat.event_id == event_id,
                EventSeat.is_active.is_(True),
                EventSeat.status == SeatStatus.FREE,
            )
        )
        for seat in free_active_result.scalars().all():
            seat.is_active = False

        seat_map_version = SeatMapVersion(
            event_id=event_id,
            version=next_version,
            mode=payload.mode,
            raw_json=payload.data,
            is_active=True,
            created_by_staff_user_id=staff_user_id,
            created_at=datetime.now(UTC),
        )
        session.add(seat_map_version)
        await session.flush()

        existing_by_code = {seat.seat_code: seat for seat in non_free_active}
        for item in seats:
            if item["seat_code"] in existing_by_code:
                existing = existing_by_code[item["seat_code"]]
                existing.is_active = True
                if item.get("ticket_category_id"):
                    existing.ticket_category_id = item["ticket_category_id"]
                continue
            session.add(
                EventSeat(
                    event_id=event_id,
                    seat_map_version_id=seat_map_version.id,
                    ticket_category_id=item.get("ticket_category_id"),
                    sector_name=item.get("sector_name"),
                    row_label=item.get("row_label"),
                    seat_number=item.get("seat_number"),
                    seat_label=item.get("seat_label"),
                    seat_code=item["seat_code"],
                    status=SeatStatus.FREE,
                    reserved_until=None,
                    is_active=True,
                )
            )

        event.has_seat_map = True
        event.updated_by_staff_user_id = staff_user_id
        await session.commit()
        await session.refresh(seat_map_version)
        return seat_map_version

    async def list_active_seats(self, session: AsyncSession, event_id: UUID) -> list[EventSeat]:
        result = await session.execute(
            select(EventSeat)
            .where(EventSeat.event_id == event_id, EventSeat.is_active.is_(True))
            .order_by(EventSeat.sector_name, EventSeat.row_label, EventSeat.seat_number)
        )
        return list(result.scalars().all())


event_service = EventService()
