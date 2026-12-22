from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.message import TicketMessage


class MessageRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_ticket(
        self,
        ticket_id: int,
        *,
        include_internal: bool,
    ) -> list[TicketMessage]:
        stmt = (
            select(TicketMessage)
            .where(TicketMessage.ticket_id == ticket_id)
            .options(
                joinedload(TicketMessage.sender),
                selectinload(TicketMessage.attachments),
            )
            .order_by(TicketMessage.created_at.asc(), TicketMessage.id.asc())
        )
        if not include_internal:
            stmt = stmt.where(TicketMessage.is_internal.is_(False))
        return list(self.db.scalars(stmt).unique().all())

    def get_by_id(self, message_id: int) -> TicketMessage | None:
        stmt = (
            select(TicketMessage)
            .where(TicketMessage.id == message_id)
            .options(
                joinedload(TicketMessage.sender),
                selectinload(TicketMessage.attachments),
            )
        )
        return self.db.scalar(stmt)
