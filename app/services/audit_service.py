from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import AuditActorType
from app.models.audit import AuditLog


class AuditService:
    async def log(
        self,
        session: AsyncSession,
        *,
        actor_type: AuditActorType,
        action: str,
        entity_type: str,
        entity_id: str,
        actor_staff_user_id: str | None = None,
        actor_customer_id: str | None = None,
        before_json: dict | None = None,
        after_json: dict | None = None,
        metadata_json: dict | None = None,
        request_id: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        session.add(
            AuditLog(
                request_id=request_id,
                actor_type=actor_type,
                actor_staff_user_id=actor_staff_user_id,
                actor_customer_id=actor_customer_id,
                action=action,
                entity_type=entity_type,
                entity_id=entity_id,
                before_json=before_json,
                after_json=after_json,
                metadata_json=metadata_json,
                ip_address=ip_address,
                user_agent=user_agent,
                created_at=datetime.now(UTC),
            )
        )


audit_service = AuditService()
