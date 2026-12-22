from pydantic import BaseModel

from app.schemas.message import ActivityLogResponse


class StatusBreakdownItem(BaseModel):
    status: str
    count: int


class PriorityBreakdownItem(BaseModel):
    priority: str
    count: int


class CategoryBreakdownItem(BaseModel):
    category_id: int
    category_name: str
    count: int


class AgentPerformanceItem(BaseModel):
    agent_id: int
    agent_name: str
    department: str | None = None
    assigned_total: int
    open_tickets: int
    resolved_tickets: int
    avg_resolution_hours: float | None = None


class DailyVolumeItem(BaseModel):
    date: str
    created: int
    resolved: int


class AdminDashboardResponse(BaseModel):
    total_tickets: int
    open_tickets: int
    pending_tickets: int
    resolved_tickets: int
    closed_tickets: int
    overdue_tickets: int
    unassigned_tickets: int
    total_agents: int
    total_customers: int
    avg_resolution_hours: float | None = None
    recent_activity: list[ActivityLogResponse] = []


class AdminAnalyticsResponse(BaseModel):
    by_status: list[StatusBreakdownItem]
    by_priority: list[PriorityBreakdownItem]
    by_category: list[CategoryBreakdownItem]
    agent_performance: list[AgentPerformanceItem]
    volume_last_14_days: list[DailyVolumeItem]
    sla_compliance_rate: float | None = None


class CustomerDashboardResponse(BaseModel):
    total_tickets: int
    open_tickets: int
    waiting_on_me: int
    resolved_tickets: int
    closed_tickets: int


class AgentDashboardResponse(BaseModel):
    assigned_total: int
    open_assigned: int
    in_progress_assigned: int
    waiting_customer: int
    resolved_by_me: int
    overdue_assigned: int
    unassigned_queue: int
