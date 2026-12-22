from sqlalchemy.orm import Session

from app.core.exceptions import (
    BadRequestException,
    ForbiddenException,
    NotFoundException,
)
from app.models.enums import ActivityAction, TicketStatus, UserRole
from app.models.message import TicketMessage
from app.models.user import User
from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.message_repository import MessageRepository
from app.repositories.ticket_repository import TicketRepository
from app.schemas.message import MessageCreateRequest, MessageResponse
from app.services.ticket_service import TicketService


class MessageService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.tickets = TicketRepository(db)
        self.messages = MessageRepository(db)
        self.activity_logs = ActivityLogRepository(db)
        self.ticket_service = TicketService(db)

    def list_messages(self, user: User, ticket_id: int) -> list[MessageResponse]:
        ticket = self.tickets.get_by_id(ticket_id)
        if not ticket:
            raise NotFoundException("Ticket not found")

        self.ticket_service.ensure_can_view_ticket(user, ticket)
        include_internal = user.role in {UserRole.ADMIN, UserRole.AGENT}
        rows = self.messages.list_for_ticket(ticket.id, include_internal=include_internal)
        return [MessageResponse.model_validate(row) for row in rows]

    def add_message(
        self,
        user: User,
        ticket_id: int,
        payload: MessageCreateRequest,
    ) -> MessageResponse:
        ticket = self.tickets.get_by_id(ticket_id)
        if not ticket:
            raise NotFoundException("Ticket not found")

        body = payload.body.strip()
        if not body:
            raise BadRequestException("Message body cannot be empty")

        if user.role == UserRole.CUSTOMER:
            if ticket.customer_id != user.id:
                raise ForbiddenException("You do not have access to this ticket")
            if payload.is_internal:
                raise ForbiddenException("Customers cannot create internal notes")
        elif user.role == UserRole.AGENT:
            if ticket.assigned_agent_id != user.id:
                raise ForbiddenException("Accept or be assigned this ticket before replying")

        if ticket.status == TicketStatus.CLOSED and not payload.is_internal:
            raise BadRequestException("Cannot post public replies on a closed ticket")

        message = TicketMessage(
            ticket_id=ticket.id,
            sender_id=user.id,
            body=body,
            is_internal=payload.is_internal,
        )
        self.db.add(message)

        if payload.is_internal:
            self.activity_logs.add_entry(
                ticket_id=ticket.id,
                actor_id=user.id,
                action=ActivityAction.INTERNAL_NOTE_ADDED,
                description=f"Internal note added by {user.full_name}",
            )
        else:
            self.activity_logs.add_entry(
                ticket_id=ticket.id,
                actor_id=user.id,
                action=ActivityAction.REPLIED,
                description=f"Reply posted by {user.full_name}",
            )
            # Automatically resume ticket when customer responds to WAITING_FOR_CUSTOMER
            if (
                user.role == UserRole.CUSTOMER
                and ticket.status == TicketStatus.WAITING_FOR_CUSTOMER
            ):
                ticket.status = TicketStatus.IN_PROGRESS
                self.activity_logs.add_entry(
                    ticket_id=ticket.id,
                    actor_id=user.id,
                    action=ActivityAction.STATUS_CHANGED,
                    field_name="status",
                    old_value=TicketStatus.WAITING_FOR_CUSTOMER.value,
                    new_value=TicketStatus.IN_PROGRESS.value,
                    description="Status automatically updated to IN_PROGRESS after customer reply",
                )
                self.db.add(ticket)

        self.db.commit()
        loaded = self.messages.get_by_id(message.id)
        return MessageResponse.model_validate(loaded)
