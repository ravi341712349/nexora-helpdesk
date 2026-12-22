from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    BadRequestException,
    ForbiddenException,
    NotFoundException,
)
from app.models.attachment import TicketAttachment
from app.models.enums import ActivityAction, TicketPriority, TicketStatus, UserRole
from app.models.ticket import Ticket
from app.models.user import User
from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.ticket_repository import ACTIVE_STATUSES, TicketRepository
from app.schemas.common import PaginatedResponse
from app.schemas.ticket import (
    TicketCreateRequest,
    TicketDetailResponse,
    TicketListItemResponse,
    TicketReopenRequest,
    TicketStatusUpdateRequest,
    TicketUpdateRequest,
)
from app.utils.pagination import build_pagination_meta, normalize_pagination
from app.utils.ticket_number import compute_due_at, format_ticket_number
from app.utils.validators import (
    ALLOWED_STATUS_TRANSITIONS,
    sanitize_and_validate_filename,
    validate_status_transition,
)


def _as_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_is_overdue(ticket: Ticket) -> bool:
    if ticket.status not in ACTIVE_STATUSES or ticket.due_at is None:
        return False
    return _as_utc(ticket.due_at) < datetime.now(timezone.utc)


class TicketService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.tickets = TicketRepository(db)
        self.categories = CategoryRepository(db)
        self.activity_logs = ActivityLogRepository(db)

    def ensure_can_view_ticket(self, user: User, ticket: Ticket) -> None:
        if user.role == UserRole.ADMIN:
            return
        if user.role == UserRole.CUSTOMER:
            if ticket.customer_id != user.id:
                raise ForbiddenException("You do not have access to this ticket")
            return
        if user.role == UserRole.AGENT:
            if ticket.assigned_agent_id is not None and ticket.assigned_agent_id != user.id:
                raise ForbiddenException("You do not have access to this ticket")
            return
        raise ForbiddenException("Access denied")

    def ensure_can_modify_ticket(self, user: User, ticket: Ticket) -> None:
        if user.role == UserRole.ADMIN:
            return
        if user.role == UserRole.AGENT:
            if ticket.assigned_agent_id != user.id:
                raise ForbiddenException(
                    "Accept or be assigned this ticket before modifying it"
                )
            return
        raise ForbiddenException("Customers cannot modify ticket workflow fields")

    def create_ticket(self, customer: User, payload: TicketCreateRequest) -> TicketDetailResponse:
        if customer.role != UserRole.CUSTOMER:
            raise ForbiddenException("Only customer accounts can submit support tickets")

        category = self.categories.get_by_id(payload.category_id)
        if not category or not category.is_active:
            raise BadRequestException("Selected category is invalid or inactive")

        now = datetime.now(timezone.utc)
        temp_number = f"NX-TMP-{uuid4().hex[:12]}"
        ticket = Ticket(
            ticket_number=temp_number,
            subject=payload.subject,
            description=payload.description,
            customer_id=customer.id,
            category_id=category.id,
            priority=payload.priority,
            status=TicketStatus.NEW,
            due_at=compute_due_at(payload.priority, category.default_sla_hours, now),
        )
        self.db.add(ticket)
        self.db.flush()

        ticket.ticket_number = format_ticket_number(ticket.id, now)
        self.activity_logs.add_entry(
            ticket_id=ticket.id,
            actor_id=customer.id,
            action=ActivityAction.CREATED,
            description=f"Ticket {ticket.ticket_number} created by {customer.full_name}",
        )
        self.db.commit()
        return self.get_ticket_detail(customer, ticket.id)

    def list_tickets(
        self,
        user: User,
        *,
        scope: str = "all",
        search: Optional[str] = None,
        status: Optional[TicketStatus] = None,
        priority: Optional[TicketPriority] = None,
        category_id: Optional[int] = None,
        assigned_agent_id: Optional[int] = None,
        unassigned: bool = False,
        overdue: bool = False,
        created_from: Optional[datetime] = None,
        created_to: Optional[datetime] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[TicketListItemResponse]:
        offset, safe_size = normalize_pagination(page, page_size)

        customer_id_filter: Optional[int] = None
        agent_accessible_id: Optional[int] = None
        effective_assigned_id = assigned_agent_id
        effective_unassigned = unassigned

        if user.role == UserRole.CUSTOMER:
            customer_id_filter = user.id
            effective_assigned_id = None
            effective_unassigned = False
        elif user.role == UserRole.AGENT:
            agent_accessible_id = user.id
            if scope == "assigned":
                effective_assigned_id = user.id
                effective_unassigned = False
            elif scope == "unassigned":
                effective_unassigned = True
                effective_assigned_id = None
            else:
                if effective_assigned_id is not None and effective_assigned_id != user.id:
                    raise ForbiddenException("Agents cannot filter tickets assigned to other agents")

        items, total = self.tickets.list_tickets(
            customer_id=customer_id_filter,
            assigned_agent_id=effective_assigned_id,
            agent_accessible_id=agent_accessible_id,
            unassigned_only=effective_unassigned,
            search=search,
            status=status,
            priority=priority,
            category_id=category_id,
            overdue_only=overdue,
            created_from=created_from,
            created_to=created_to,
            sort_by=sort_by,
            sort_order=sort_order,
            offset=offset,
            limit=safe_size,
        )

        serialized = [self._to_list_item(ticket) for ticket in items]
        return PaginatedResponse(
            items=serialized,
            meta=build_pagination_meta(page, safe_size, total),
        )

    def get_ticket_detail(self, user: User, ticket_id: int) -> TicketDetailResponse:
        ticket = self.tickets.get_detail_by_id(ticket_id)
        if not ticket:
            raise NotFoundException("Ticket not found")

        self.ensure_can_view_ticket(user, ticket)

        logs = list(ticket.activity_logs)
        if user.role == UserRole.CUSTOMER:
            logs = [
                log for log in logs if log.action != ActivityAction.INTERNAL_NOTE_ADDED.value
            ]

        base = self._to_list_item(ticket)
        return TicketDetailResponse(
            **base.model_dump(),
            description=ticket.description,
            attachments=ticket.attachments,
            activity_logs=logs,
            allowed_next_statuses=sorted(
                ALLOWED_STATUS_TRANSITIONS.get(ticket.status, set()),
                key=lambda s: s.value,
            ),
        )

    def update_ticket(
        self,
        user: User,
        ticket_id: int,
        payload: TicketUpdateRequest,
    ) -> TicketDetailResponse:
        ticket = self.tickets.get_by_id(ticket_id)
        if not ticket:
            raise NotFoundException("Ticket not found")

        self.ensure_can_modify_ticket(user, ticket)

        if ticket.status == TicketStatus.CLOSED:
            raise BadRequestException("Closed tickets cannot be edited")

        changed = False

        if payload.subject is not None and payload.subject.strip() != ticket.subject:
            old_subject = ticket.subject
            ticket.subject = payload.subject.strip()
            self.activity_logs.add_entry(
                ticket_id=ticket.id,
                actor_id=user.id,
                action=ActivityAction.UPDATED,
                field_name="subject",
                old_value=old_subject,
                new_value=ticket.subject,
                description=f"Subject updated by {user.full_name}",
            )
            changed = True

        if payload.description is not None and payload.description.strip() != ticket.description:
            ticket.description = payload.description.strip()
            self.activity_logs.add_entry(
                ticket_id=ticket.id,
                actor_id=user.id,
                action=ActivityAction.UPDATED,
                field_name="description",
                description=f"Description updated by {user.full_name}",
            )
            changed = True

        if payload.category_id is not None and payload.category_id != ticket.category_id:
            category = self.categories.get_by_id(payload.category_id)
            if not category or not category.is_active:
                raise BadRequestException("Selected category is invalid or inactive")
            old_category = ticket.category.name if ticket.category else str(ticket.category_id)
            ticket.category_id = category.id
            self.activity_logs.add_entry(
                ticket_id=ticket.id,
                actor_id=user.id,
                action=ActivityAction.CATEGORY_CHANGED,
                field_name="category",
                old_value=old_category,
                new_value=category.name,
                description=f"Category changed from {old_category} to {category.name}",
            )
            changed = True

        if payload.priority is not None and payload.priority != ticket.priority:
            old_priority = ticket.priority.value
            ticket.priority = payload.priority
            category_sla = ticket.category.default_sla_hours if ticket.category else 24
            ticket.due_at = compute_due_at(
                payload.priority, category_sla, _as_utc(ticket.created_at)
            )
            self.activity_logs.add_entry(
                ticket_id=ticket.id,
                actor_id=user.id,
                action=ActivityAction.PRIORITY_CHANGED,
                field_name="priority",
                old_value=old_priority,
                new_value=payload.priority.value,
                description=f"Priority changed from {old_priority} to {payload.priority.value}",
            )
            changed = True

        if changed:
            self.db.add(ticket)
            self.db.commit()

        return self.get_ticket_detail(user, ticket.id)

    def change_status(
        self,
        user: User,
        ticket_id: int,
        payload: TicketStatusUpdateRequest,
    ) -> TicketDetailResponse:
        ticket = self.tickets.get_by_id(ticket_id)
        if not ticket:
            raise NotFoundException("Ticket not found")

        self.ensure_can_modify_ticket(user, ticket)

        old_status = ticket.status
        new_status = payload.status
        if old_status == new_status:
            return self.get_ticket_detail(user, ticket.id)

        validate_status_transition(old_status, new_status)

        now = datetime.now(timezone.utc)
        ticket.status = new_status

        if new_status == TicketStatus.RESOLVED:
            ticket.resolved_at = now
        elif new_status == TicketStatus.CLOSED:
            if ticket.resolved_at is None:
                ticket.resolved_at = now
            ticket.closed_at = now
        elif new_status in {TicketStatus.OPEN, TicketStatus.IN_PROGRESS}:
            if old_status == TicketStatus.RESOLVED:
                ticket.reopened_count += 1
                ticket.resolved_at = None

        description = f"Status changed from {old_status.value} to {new_status.value} by {user.full_name}"
        if payload.note and payload.note.strip():
            description = f"{description} — {payload.note.strip()}"

        self.activity_logs.add_entry(
            ticket_id=ticket.id,
            actor_id=user.id,
            action=ActivityAction.STATUS_CHANGED,
            field_name="status",
            old_value=old_status.value,
            new_value=new_status.value,
            description=description,
        )
        self.db.add(ticket)
        self.db.commit()
        return self.get_ticket_detail(user, ticket.id)

    def reopen_ticket(
        self,
        user: User,
        ticket_id: int,
        payload: TicketReopenRequest,
    ) -> TicketDetailResponse:
        ticket = self.tickets.get_by_id(ticket_id)
        if not ticket:
            raise NotFoundException("Ticket not found")

        if user.role == UserRole.CUSTOMER and ticket.customer_id != user.id:
            raise ForbiddenException("You can only reopen your own tickets")
        if user.role == UserRole.AGENT and ticket.assigned_agent_id != user.id:
            raise ForbiddenException("You can only reopen tickets assigned to you")

        if ticket.status != TicketStatus.RESOLVED:
            raise BadRequestException("Only RESOLVED tickets can be reopened")

        if ticket.resolved_at is not None:
            deadline = _as_utc(ticket.resolved_at) + timedelta(days=settings.reopen_window_days)
            if datetime.now(timezone.utc) > deadline:
                raise BadRequestException(
                    f"Tickets can only be reopened within {settings.reopen_window_days} days of resolution"
                )

        ticket.status = TicketStatus.OPEN
        ticket.resolved_at = None
        ticket.reopened_count += 1

        reason = payload.reason.strip() if payload.reason and payload.reason.strip() else "Customer requested follow-up"
        self.activity_logs.add_entry(
            ticket_id=ticket.id,
            actor_id=user.id,
            action=ActivityAction.REOPENED,
            field_name="status",
            old_value=TicketStatus.RESOLVED.value,
            new_value=TicketStatus.OPEN.value,
            description=f"Ticket reopened by {user.full_name}: {reason}",
        )
        self.db.add(ticket)
        self.db.commit()
        return self.get_ticket_detail(user, ticket.id)

    async def upload_attachment(
        self,
        user: User,
        ticket_id: int,
        file: UploadFile,
        message_id: Optional[int] = None,
    ) -> TicketAttachment:
        ticket = self.tickets.get_by_id(ticket_id)
        if not ticket:
            raise NotFoundException("Ticket not found")

        if user.role == UserRole.CUSTOMER:
            if ticket.customer_id != user.id:
                raise ForbiddenException("You do not have access to this ticket")
        elif user.role == UserRole.AGENT:
            if ticket.assigned_agent_id != user.id:
                raise ForbiddenException("Accept this ticket before uploading attachments")

        safe_original, stored_name = sanitize_and_validate_filename(file.filename)
        max_bytes = settings.max_upload_size_bytes
        contents = await file.read(max_bytes + 1)
        file_size = len(contents)

        if file_size == 0:
            raise BadRequestException("Uploaded file is empty")
        if file_size > max_bytes:
            raise BadRequestException(
                f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB"
            )

        upload_root = Path(settings.upload_dir).resolve()
        upload_root.mkdir(parents=True, exist_ok=True)
        dest_path = (upload_root / stored_name).resolve()
        if upload_root not in dest_path.parents:
            raise BadRequestException("Invalid upload path")

        dest_path.write_bytes(contents)

        try:
            attachment = TicketAttachment(
                ticket_id=ticket.id,
                message_id=message_id,
                uploaded_by_id=user.id,
                original_filename=safe_original,
                stored_filename=stored_name,
                content_type=file.content_type or "application/octet-stream",
                file_size_bytes=file_size,
                storage_path=str(dest_path),
            )
            self.db.add(attachment)
            self.activity_logs.add_entry(
                ticket_id=ticket.id,
                actor_id=user.id,
                action=ActivityAction.ATTACHMENT_ADDED,
                field_name="attachment",
                new_value=safe_original,
                description=f"Attachment '{safe_original}' uploaded by {user.full_name}",
            )
            self.db.commit()
            self.db.refresh(attachment)
            return attachment
        except Exception:
            dest_path.unlink(missing_ok=True)
            self.db.rollback()
            raise

    def get_attachment_for_download(
        self,
        user: User,
        ticket_id: int,
        attachment_id: int,
    ) -> TicketAttachment:
        ticket = self.tickets.get_by_id(ticket_id)
        if not ticket:
            raise NotFoundException("Ticket not found")
        self.ensure_can_view_ticket(user, ticket)

        attachment = self.db.get(TicketAttachment, attachment_id)
        if not attachment or attachment.ticket_id != ticket.id:
            raise NotFoundException("Attachment not found")

        upload_root = Path(settings.upload_dir).resolve()
        file_path = Path(attachment.storage_path).resolve()
        if upload_root not in file_path.parents or not file_path.exists():
            raise NotFoundException("Attachment file is no longer available")
        return attachment

    def _to_list_item(self, ticket: Ticket) -> TicketListItemResponse:
        return TicketListItemResponse(
            id=ticket.id,
            ticket_number=ticket.ticket_number,
            subject=ticket.subject,
            customer_id=ticket.customer_id,
            customer=ticket.customer,
            assigned_agent_id=ticket.assigned_agent_id,
            assigned_agent=ticket.assigned_agent,
            category_id=ticket.category_id,
            category=ticket.category,
            priority=ticket.priority,
            status=ticket.status,
            due_at=ticket.due_at,
            resolved_at=ticket.resolved_at,
            closed_at=ticket.closed_at,
            reopened_count=ticket.reopened_count,
            is_overdue=compute_is_overdue(ticket),
            created_at=ticket.created_at,
            updated_at=ticket.updated_at,
        )
