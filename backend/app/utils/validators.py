import re
from pathlib import Path
from uuid import uuid4

from app.core.config import settings
from app.core.exceptions import BadRequestException
from app.models.enums import TicketStatus

# Explicit ticket lifecycle state machine
ALLOWED_STATUS_TRANSITIONS: dict[TicketStatus, set[TicketStatus]] = {
    TicketStatus.NEW: {TicketStatus.OPEN, TicketStatus.IN_PROGRESS},
    TicketStatus.OPEN: {
        TicketStatus.IN_PROGRESS,
        TicketStatus.WAITING_FOR_CUSTOMER,
        TicketStatus.RESOLVED,
    },
    TicketStatus.IN_PROGRESS: {
        TicketStatus.OPEN,
        TicketStatus.WAITING_FOR_CUSTOMER,
        TicketStatus.RESOLVED,
    },
    TicketStatus.WAITING_FOR_CUSTOMER: {
        TicketStatus.OPEN,
        TicketStatus.IN_PROGRESS,
        TicketStatus.RESOLVED,
    },
    TicketStatus.RESOLVED: {TicketStatus.CLOSED, TicketStatus.OPEN},
    TicketStatus.CLOSED: set(),
}


def validate_status_transition(current: TicketStatus, target: TicketStatus) -> None:
    if current == target:
        return
    allowed = ALLOWED_STATUS_TRANSITIONS.get(current, set())
    if target not in allowed:
        allowed_names = ", ".join(sorted(s.value for s in allowed)) or "none (terminal state)"
        raise BadRequestException(
            f"Invalid status transition from {current.value} to {target.value}. "
            f"Allowed transitions: {allowed_names}"
        )


def slugify(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", name.strip().lower()).strip("-")
    if not cleaned:
        raise BadRequestException("Name must contain alphanumeric characters")
    return cleaned[:80]


def sanitize_and_validate_filename(original_filename: str | None) -> tuple[str, str]:
    """Validate extension and return (safe_original_name, unique_stored_name)."""
    if not original_filename:
        raise BadRequestException("Attachment filename is missing")

    base_name = Path(original_filename).name.strip()
    if not base_name or base_name in {".", ".."}:
        raise BadRequestException("Invalid attachment filename")

    ext = Path(base_name).suffix.lower()
    if ext not in settings.allowed_extension_set:
        allowed = ", ".join(sorted(settings.allowed_extension_set))
        raise BadRequestException(f"File type '{ext or 'unknown'}' is not allowed. Allowed: {allowed}")

    safe_original = re.sub(r"[^a-zA-Z0-9._ -]", "_", base_name)[:200]
    stored_name = f"{uuid4().hex}{ext}"
    return safe_original, stored_name
