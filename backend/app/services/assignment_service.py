from sqlalchemy.orm import Session

from app.core.exceptions import (
    BadRequestException,
    ForbiddenException,
    NotFoundException,
)
from app.models.enums import ActivityAction, TicketStatus, UserRole
from app.models.user import User
from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.ticket_repository import TicketRepository
from app.repositories.user_repository import UserRepository
from app.schemas.ticket import TicketAssignRequest, TicketDetailResponse
from app.services.ticket_service import TicketService


class AssignmentService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.tickets = TicketRepository(db)
        self.users = UserRepository(db)
        self.activity_logs = ActivityLogRepository(db)
        self.ticket_service = TicketService(db)

    def assign_ticket(
        self,
        actor: User,
        ticket_id: int,
        payload: TicketAssignRequest,
    ) -> TicketDetailResponse:
        ticket = self.tickets.get_by_id(ticket_id)
        if not ticket:
            raise NotFoundException("Ticket not found")

        if actor.role == UserRole.CUSTOMER:
            raise ForbiddenException("Customers cannot assign tickets")

        target_agent_id = payload.assigned_agent_id

        # Agents may only self-assign unassigned tickets
        if actor.role == UserRole.AGENT:
            if target_agent_id != actor.id:
                raise ForbiddenException("Agents can only accept unassigned tickets for themselves")
            if ticket.assigned_agent_id is not None and ticket.assigned_agent_id != actor.id:
                raise ForbiddenException("Ticket is already assigned to another agent")

        if ticket.status == TicketStatus.CLOSED:
            raise BadRequestException("Closed tickets cannot be reassigned")

        previous_agent = ticket.assigned_agent
        previous_name = previous_agent.full_name if previous_agent else "Unassigned"

        if target_agent_id is None:
            if ticket.assigned_agent_id is None:
                return self.ticket_service.get_ticket_detail(actor, ticket.id)
            ticket.assigned_agent_id = None
            self.activity_logs.add_entry(
                ticket_id=ticket.id,
                actor_id=actor.id,
                action=ActivityAction.UNASSIGNED,
                field_name="assigned_agent",
                old_value=previous_name,
                new_value="Unassigned",
                description=f"Ticket unassigned from {previous_name} by {actor.full_name}",
            )
        else:
            agent = self.users.get_by_id(target_agent_id)
            if not agent or not agent.is_active:
                raise BadRequestException("Target agent account does not exist or is inactive")
            if agent.role not in {UserRole.AGENT, UserRole.ADMIN}:
                raise BadRequestException("Tickets can only be assigned to support agents or admins")

            if ticket.assigned_agent_id == agent.id:
                return self.ticket_service.get_ticket_detail(actor, ticket.id)

            is_reassignment = ticket.assigned_agent_id is not None
            ticket.assigned_agent_id = agent.id

            if ticket.status == TicketStatus.NEW:
                ticket.status = TicketStatus.OPEN
                self.activity_logs.add_entry(
                    ticket_id=ticket.id,
                    actor_id=actor.id,
                    action=ActivityAction.STATUS_CHANGED,
                    field_name="status",
                    old_value=TicketStatus.NEW.value,
                    new_value=TicketStatus.OPEN.value,
                    description=f"Status moved to OPEN on assignment to {agent.full_name}",
                )

            action = ActivityAction.REASSIGNED if is_reassignment else ActivityAction.ASSIGNED
            desc = (
                f"Ticket reassigned from {previous_name} to {agent.full_name} by {actor.full_name}"
                if is_reassignment
                else f"Ticket assigned to {agent.full_name} by {actor.full_name}"
            )
            self.activity_logs.add_entry(
                ticket_id=ticket.id,
                actor_id=actor.id,
                action=action,
                field_name="assigned_agent",
                old_value=previous_name,
                new_value=agent.full_name,
                description=desc,
            )

        self.db.add(ticket)
        self.db.commit()
        return self.ticket_service.get_ticket_detail(actor, ticket.id)
