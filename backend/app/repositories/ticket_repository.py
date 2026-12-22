from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import asc, case, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.activity_log import TicketActivityLog
from app.models.enums import TicketPriority, TicketStatus
from app.models.ticket import Ticket

ACTIVE_STATUSES = [
    TicketStatus.NEW,
    TicketStatus.OPEN,
    TicketStatus.IN_PROGRESS,
    TicketStatus.WAITING_FOR_CUSTOMER,
]

PRIORITY_RANK_EXPR = case(
    (Ticket.priority == TicketPriority.URGENT, 4),
    (Ticket.priority == TicketPriority.HIGH, 3),
    (Ticket.priority == TicketPriority.MEDIUM, 2),
    (Ticket.priority == TicketPriority.LOW, 1),
    else_=0,
)

SORT_COLUMNS = {
    "created_at": Ticket.created_at,
    "updated_at": Ticket.updated_at,
    "due_at": Ticket.due_at,
    "status": Ticket.status,
    "ticket_number": Ticket.ticket_number,
    "priority": PRIORITY_RANK_EXPR,
}


class TicketRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, ticket_id: int) -> Optional[Ticket]:
        stmt = (
            select(Ticket)
            .where(Ticket.id == ticket_id)
            .options(
                joinedload(Ticket.customer),
                joinedload(Ticket.assigned_agent),
                joinedload(Ticket.category),
            )
        )
        return self.db.scalar(stmt)

    def get_detail_by_id(self, ticket_id: int) -> Optional[Ticket]:
        stmt = (
            select(Ticket)
            .where(Ticket.id == ticket_id)
            .options(
                joinedload(Ticket.customer),
                joinedload(Ticket.assigned_agent),
                joinedload(Ticket.category),
                selectinload(Ticket.attachments),
                selectinload(Ticket.activity_logs).joinedload(TicketActivityLog.actor),
            )
        )
        return self.db.scalar(stmt)

    def list_tickets(
        self,
        *,
        customer_id: Optional[int] = None,
        assigned_agent_id: Optional[int] = None,
        agent_accessible_id: Optional[int] = None,
        unassigned_only: bool = False,
        search: Optional[str] = None,
        status: Optional[TicketStatus] = None,
        priority: Optional[TicketPriority] = None,
        category_id: Optional[int] = None,
        overdue_only: bool = False,
        created_from: Optional[datetime] = None,
        created_to: Optional[datetime] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[Ticket], int]:
        filters = []

        if customer_id is not None:
            filters.append(Ticket.customer_id == customer_id)

        if agent_accessible_id is not None:
            filters.append(
                or_(
                    Ticket.assigned_agent_id == agent_accessible_id,
                    Ticket.assigned_agent_id.is_(None),
                )
            )

        if assigned_agent_id is not None:
            filters.append(Ticket.assigned_agent_id == assigned_agent_id)

        if unassigned_only:
            filters.append(Ticket.assigned_agent_id.is_(None))

        if search:
            term = f"%{search.strip()}%"
            filters.append(
                or_(
                    Ticket.ticket_number.ilike(term),
                    Ticket.subject.ilike(term),
                )
            )

        if status is not None:
            filters.append(Ticket.status == status)

        if priority is not None:
            filters.append(Ticket.priority == priority)

        if category_id is not None:
            filters.append(Ticket.category_id == category_id)

        if overdue_only:
            now = datetime.now(timezone.utc)
            filters.append(Ticket.due_at.is_not(None))
            filters.append(Ticket.due_at < now)
            filters.append(Ticket.status.in_(ACTIVE_STATUSES))

        if created_from is not None:
            filters.append(Ticket.created_at >= created_from)

        if created_to is not None:
            filters.append(Ticket.created_at <= created_to)

        sort_col = SORT_COLUMNS.get(sort_by, Ticket.created_at)
        order_expr = asc(sort_col) if sort_order.lower() == "asc" else desc(sort_col)

        count_stmt = select(func.count(Ticket.id))
        data_stmt = (
            select(Ticket)
            .options(
                joinedload(Ticket.customer),
                joinedload(Ticket.assigned_agent),
                joinedload(Ticket.category),
            )
            .order_by(order_expr, desc(Ticket.id))
            .offset(offset)
            .limit(limit)
        )

        if filters:
            count_stmt = count_stmt.where(*filters)
            data_stmt = data_stmt.where(*filters)

        total = int(self.db.scalar(count_stmt) or 0)
        items = list(self.db.scalars(data_stmt).unique().all())
        return items, total
