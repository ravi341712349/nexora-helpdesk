from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.activity_log import TicketActivityLog
from app.models.enums import ActivityAction


class ActivityLogRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add_entry(
        self,
        *,
        ticket_id: int,
        actor_id: Optional[int],
        action: ActivityAction | str,
        description: str,
        field_name: Optional[str] = None,
        old_value: Optional[str] = None,
        new_value: Optional[str] = None,
    ) -> TicketActivityLog:
        entry = TicketActivityLog(
            ticket_id=ticket_id,
            actor_id=actor_id,
            action=action.value if isinstance(action, ActivityAction) else action,
            field_name=field_name,
            old_value=str(old_value)[:255] if old_value is not None else None,
            new_value=str(new_value)[:255] if new_value is not None else None,
            description=description[:500],
        )
        self.db.add(entry)
        return entry

    def list_recent(self, limit: int = 15) -> list[TicketActivityLog]:
        stmt = (
            select(TicketActivityLog)
            .options(joinedload(TicketActivityLog.actor))
            .order_by(TicketActivityLog.created_at.desc(), TicketActivityLog.id.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def list_for_ticket(
        self,
        ticket_id: int,
        *,
        exclude_internal_events: bool = False,
    ) -> list[TicketActivityLog]:
        stmt = (
            select(TicketActivityLog)
            .where(TicketActivityLog.ticket_id == ticket_id)
            .options(joinedload(TicketActivityLog.actor))
            .order_by(TicketActivityLog.created_at.desc(), TicketActivityLog.id.desc())
        )
        if exclude_internal_events:
            stmt = stmt.where(
                TicketActivityLog.action != ActivityAction.INTERNAL_NOTE_ADDED.value
            )
        return list(self.db.scalars(stmt).all())
