from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.category import TicketCategory
from app.models.enums import TicketPriority, TicketStatus, UserRole
from app.models.ticket import Ticket
from app.models.user import User
from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.ticket_repository import ACTIVE_STATUSES
from app.repositories.user_repository import UserRepository
from app.schemas.dashboard import (
    AdminAnalyticsResponse,
    AdminDashboardResponse,
    AgentDashboardResponse,
    AgentPerformanceItem,
    CategoryBreakdownItem,
    CustomerDashboardResponse,
    DailyVolumeItem,
    PriorityBreakdownItem,
    StatusBreakdownItem,
)
from app.schemas.message import ActivityLogResponse
from app.schemas.user import AgentWorkloadResponse, UserResponse


def _to_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _avg_resolution_hours(tickets: list[Ticket]) -> float | None:
    durations: list[float] = []
    for ticket in tickets:
        if ticket.resolved_at and ticket.created_at:
            delta = _to_utc(ticket.resolved_at) - _to_utc(ticket.created_at)
            hours = delta.total_seconds() / 3600.0
            if hours >= 0:
                durations.append(hours)
    if not durations:
        return None
    return round(sum(durations) / len(durations), 2)


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.activity_logs = ActivityLogRepository(db)

    def get_admin_dashboard(self) -> AdminDashboardResponse:
        now = datetime.now(timezone.utc)
        total = int(self.db.scalar(select(func.count(Ticket.id))) or 0)
        open_count = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(
                    Ticket.status.in_(
                        [TicketStatus.NEW, TicketStatus.OPEN, TicketStatus.IN_PROGRESS]
                    )
                )
            )
            or 0
        )
        pending_count = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(
                    Ticket.status == TicketStatus.WAITING_FOR_CUSTOMER
                )
            )
            or 0
        )
        resolved_count = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(Ticket.status == TicketStatus.RESOLVED)
            )
            or 0
        )
        closed_count = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(Ticket.status == TicketStatus.CLOSED)
            )
            or 0
        )
        overdue_count = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(
                    Ticket.due_at.is_not(None),
                    Ticket.due_at < now,
                    Ticket.status.in_(ACTIVE_STATUSES),
                )
            )
            or 0
        )
        unassigned_count = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(
                    Ticket.assigned_agent_id.is_(None),
                    Ticket.status.in_(ACTIVE_STATUSES),
                )
            )
            or 0
        )

        resolved_tickets = list(
            self.db.scalars(
                select(Ticket).where(Ticket.resolved_at.is_not(None))
            ).all()
        )
        recent = self.activity_logs.list_recent(limit=12)

        return AdminDashboardResponse(
            total_tickets=total,
            open_tickets=open_count,
            pending_tickets=pending_count,
            resolved_tickets=resolved_count,
            closed_tickets=closed_count,
            overdue_tickets=overdue_count,
            unassigned_tickets=unassigned_count,
            total_agents=self.users.count_by_role(UserRole.AGENT),
            total_customers=self.users.count_by_role(UserRole.CUSTOMER),
            avg_resolution_hours=_avg_resolution_hours(resolved_tickets),
            recent_activity=[ActivityLogResponse.model_validate(item) for item in recent],
        )

    def get_admin_analytics(self) -> AdminAnalyticsResponse:
        status_rows = self.db.execute(
            select(Ticket.status, func.count(Ticket.id)).group_by(Ticket.status)
        ).all()
        status_map = {row[0].value: int(row[1]) for row in status_rows}
        by_status = [
            StatusBreakdownItem(status=s.value, count=status_map.get(s.value, 0))
            for s in TicketStatus
        ]

        priority_rows = self.db.execute(
            select(Ticket.priority, func.count(Ticket.id)).group_by(Ticket.priority)
        ).all()
        priority_map = {row[0].value: int(row[1]) for row in priority_rows}
        by_priority = [
            PriorityBreakdownItem(priority=p.value, count=priority_map.get(p.value, 0))
            for p in TicketPriority
        ]

        cat_rows = self.db.execute(
            select(TicketCategory.id, TicketCategory.name, func.count(Ticket.id))
            .outerjoin(Ticket, Ticket.category_id == TicketCategory.id)
            .group_by(TicketCategory.id, TicketCategory.name)
            .order_by(func.count(Ticket.id).desc())
        ).all()
        by_category = [
            CategoryBreakdownItem(category_id=int(r[0]), category_name=str(r[1]), count=int(r[2]))
            for r in cat_rows
        ]

        agents = list(
            self.db.scalars(
                select(User)
                .where(User.role.in_([UserRole.AGENT, UserRole.ADMIN]))
                .order_by(User.full_name.asc())
            ).all()
        )
        all_tickets = list(self.db.scalars(select(Ticket)).all())
        tickets_by_agent: dict[int, list[Ticket]] = defaultdict(list)
        for t in all_tickets:
            if t.assigned_agent_id is not None:
                tickets_by_agent[t.assigned_agent_id].append(t)

        agent_performance: list[AgentPerformanceItem] = []
        for agent in agents:
            agent_tickets = tickets_by_agent.get(agent.id, [])
            open_cnt = sum(1 for t in agent_tickets if t.status in ACTIVE_STATUSES)
            resolved_list = [
                t for t in agent_tickets if t.status in {TicketStatus.RESOLVED, TicketStatus.CLOSED}
            ]
            agent_performance.append(
                AgentPerformanceItem(
                    agent_id=agent.id,
                    agent_name=agent.full_name,
                    department=agent.department,
                    assigned_total=len(agent_tickets),
                    open_tickets=open_cnt,
                    resolved_tickets=len(resolved_list),
                    avg_resolution_hours=_avg_resolution_hours(resolved_list),
                )
            )

        # Last 14 days volume
        today = datetime.now(timezone.utc).date()
        created_by_day: dict[str, int] = defaultdict(int)
        resolved_by_day: dict[str, int] = defaultdict(int)
        sla_evaluated = 0
        sla_met = 0

        for t in all_tickets:
            c_date = _to_utc(t.created_at).date()
            created_by_day[c_date.isoformat()] += 1
            if t.resolved_at:
                r_date = _to_utc(t.resolved_at).date()
                resolved_by_day[r_date.isoformat()] += 1
                if t.due_at:
                    sla_evaluated += 1
                    if _to_utc(t.resolved_at) <= _to_utc(t.due_at):
                        sla_met += 1

        volume = []
        for offset in range(13, -1, -1):
            day = (today - timedelta(days=offset)).isoformat()
            volume.append(
                DailyVolumeItem(
                    date=day,
                    created=created_by_day.get(day, 0),
                    resolved=resolved_by_day.get(day, 0),
                )
            )

        sla_rate = round((sla_met / sla_evaluated) * 100, 1) if sla_evaluated > 0 else None

        return AdminAnalyticsResponse(
            by_status=by_status,
            by_priority=by_priority,
            by_category=by_category,
            agent_performance=agent_performance,
            volume_last_14_days=volume,
            sla_compliance_rate=sla_rate,
        )

    def get_agent_workloads(self) -> list[AgentWorkloadResponse]:
        agents = list(
            self.db.scalars(
                select(User)
                .where(User.role.in_([UserRole.AGENT, UserRole.ADMIN]))
                .order_by(User.full_name.asc())
            ).all()
        )
        all_tickets = list(self.db.scalars(select(Ticket)).all())
        by_agent: dict[int, list[Ticket]] = defaultdict(list)
        for t in all_tickets:
            if t.assigned_agent_id is not None:
                by_agent[t.assigned_agent_id].append(t)

        results: list[AgentWorkloadResponse] = []
        for agent in agents:
            tickets = by_agent.get(agent.id, [])
            base = UserResponse.model_validate(agent)
            results.append(
                AgentWorkloadResponse(
                    **base.model_dump(),
                    assigned_count=len(tickets),
                    open_count=sum(1 for t in tickets if t.status in ACTIVE_STATUSES),
                    resolved_count=sum(
                        1 for t in tickets if t.status in {TicketStatus.RESOLVED, TicketStatus.CLOSED}
                    ),
                )
            )
        return results

    def get_customer_dashboard(self, customer: User) -> CustomerDashboardResponse:
        total = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(Ticket.customer_id == customer.id)
            )
            or 0
        )
        open_cnt = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(
                    Ticket.customer_id == customer.id,
                    Ticket.status.in_(
                        [TicketStatus.NEW, TicketStatus.OPEN, TicketStatus.IN_PROGRESS]
                    ),
                )
            )
            or 0
        )
        waiting_cnt = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(
                    Ticket.customer_id == customer.id,
                    Ticket.status == TicketStatus.WAITING_FOR_CUSTOMER,
                )
            )
            or 0
        )
        resolved_cnt = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(
                    Ticket.customer_id == customer.id,
                    Ticket.status == TicketStatus.RESOLVED,
                )
            )
            or 0
        )
        closed_cnt = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(
                    Ticket.customer_id == customer.id,
                    Ticket.status == TicketStatus.CLOSED,
                )
            )
            or 0
        )
        return CustomerDashboardResponse(
            total_tickets=total,
            open_tickets=open_cnt,
            waiting_on_me=waiting_cnt,
            resolved_tickets=resolved_cnt,
            closed_tickets=closed_cnt,
        )

    def get_agent_dashboard(self, agent: User) -> AgentDashboardResponse:
        now = datetime.now(timezone.utc)
        assigned_total = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(Ticket.assigned_agent_id == agent.id)
            )
            or 0
        )
        open_assigned = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(
                    Ticket.assigned_agent_id == agent.id,
                    Ticket.status.in_([TicketStatus.NEW, TicketStatus.OPEN]),
                )
            )
            or 0
        )
        in_progress = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(
                    Ticket.assigned_agent_id == agent.id,
                    Ticket.status == TicketStatus.IN_PROGRESS,
                )
            )
            or 0
        )
        waiting_customer = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(
                    Ticket.assigned_agent_id == agent.id,
                    Ticket.status == TicketStatus.WAITING_FOR_CUSTOMER,
                )
            )
            or 0
        )
        resolved_by_me = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(
                    Ticket.assigned_agent_id == agent.id,
                    Ticket.status.in_([TicketStatus.RESOLVED, TicketStatus.CLOSED]),
                )
            )
            or 0
        )
        overdue_assigned = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(
                    Ticket.assigned_agent_id == agent.id,
                    Ticket.due_at.is_not(None),
                    Ticket.due_at < now,
                    Ticket.status.in_(ACTIVE_STATUSES),
                )
            )
            or 0
        )
        unassigned_queue = int(
            self.db.scalar(
                select(func.count(Ticket.id)).where(
                    Ticket.assigned_agent_id.is_(None),
                    Ticket.status.in_(ACTIVE_STATUSES),
                )
            )
            or 0
        )
        return AgentDashboardResponse(
            assigned_total=assigned_total,
            open_assigned=open_assigned,
            in_progress_assigned=in_progress,
            waiting_customer=waiting_customer,
            resolved_by_me=resolved_by_me,
            overdue_assigned=overdue_assigned,
            unassigned_queue=unassigned_queue,
        )
