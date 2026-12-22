from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.models.enums import TicketPriority


def format_ticket_number(ticket_id: int, created_at: datetime | None = None) -> str:
    year = (created_at or datetime.now(timezone.utc)).year
    return f"NX-{year}-{ticket_id:05d}"


def compute_due_at(
    priority: TicketPriority,
    category_sla_hours: int,
    base_time: datetime | None = None,
) -> datetime:
    priority_hours_map = {
        TicketPriority.URGENT: settings.sla_response_hours_urgent,
        TicketPriority.HIGH: settings.sla_response_hours_high,
        TicketPriority.MEDIUM: settings.sla_response_hours_medium,
        TicketPriority.LOW: settings.sla_response_hours_low,
    }
    sla_hours = min(category_sla_hours, priority_hours_map.get(priority, 24))
    start = base_time or datetime.now(timezone.utc)
    return start + timedelta(hours=sla_hours)
