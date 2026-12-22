from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.enums import TicketPriority, TicketStatus
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.message import AttachmentResponse
from app.schemas.ticket import (
    TicketAssignRequest,
    TicketCreateRequest,
    TicketDetailResponse,
    TicketListItemResponse,
    TicketReopenRequest,
    TicketStatusUpdateRequest,
    TicketUpdateRequest,
)
from app.services.assignment_service import AssignmentService
from app.services.ticket_service import TicketService

router = APIRouter()


@router.post(
    "",
    response_model=TicketDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a support ticket (Customer)",
)
def create_ticket(
    payload: TicketCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketDetailResponse:
    return TicketService(db).create_ticket(current_user, payload)


@router.get(
    "",
    response_model=PaginatedResponse[TicketListItemResponse],
    summary="Search, filter, sort, and paginate tickets (role-scoped)",
)
def list_tickets(
    scope: Literal["all", "assigned", "unassigned"] = Query(default="all"),
    search: Optional[str] = Query(default=None, max_length=120),
    status_filter: Optional[TicketStatus] = Query(default=None, alias="status"),
    priority: Optional[TicketPriority] = Query(default=None),
    category_id: Optional[int] = Query(default=None, gt=0),
    assigned_agent_id: Optional[int] = Query(default=None, gt=0),
    unassigned: bool = Query(default=False),
    overdue: bool = Query(default=False),
    created_from: Optional[datetime] = Query(default=None),
    created_to: Optional[datetime] = Query(default=None),
    sort_by: Literal[
        "created_at", "updated_at", "due_at", "priority", "status", "ticket_number"
    ] = Query(default="created_at"),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[TicketListItemResponse]:
    return TicketService(db).list_tickets(
        current_user,
        scope=scope,
        search=search,
        status=status_filter,
        priority=priority,
        category_id=category_id,
        assigned_agent_id=assigned_agent_id,
        unassigned=unassigned,
        overdue=overdue,
        created_from=created_from,
        created_to=created_to,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{ticket_id}",
    response_model=TicketDetailResponse,
    summary="Get full ticket details including activity log",
)
def get_ticket(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketDetailResponse:
    return TicketService(db).get_ticket_detail(current_user, ticket_id)


@router.patch(
    "/{ticket_id}",
    response_model=TicketDetailResponse,
    summary="Update ticket metadata (priority, category, subject, description)",
)
def update_ticket(
    ticket_id: int,
    payload: TicketUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketDetailResponse:
    return TicketService(db).update_ticket(current_user, ticket_id, payload)


@router.patch(
    "/{ticket_id}/status",
    response_model=TicketDetailResponse,
    summary="Transition ticket status with workflow validation",
)
def update_ticket_status(
    ticket_id: int,
    payload: TicketStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketDetailResponse:
    return TicketService(db).change_status(current_user, ticket_id, payload)


@router.patch(
    "/{ticket_id}/assign",
    response_model=TicketDetailResponse,
    summary="Assign, reassign, unassign, or accept a ticket",
)
def assign_ticket(
    ticket_id: int,
    payload: TicketAssignRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketDetailResponse:
    return AssignmentService(db).assign_ticket(current_user, ticket_id, payload)


@router.post(
    "/{ticket_id}/reopen",
    response_model=TicketDetailResponse,
    summary="Reopen an eligible resolved ticket",
)
def reopen_ticket(
    ticket_id: int,
    payload: TicketReopenRequest = TicketReopenRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketDetailResponse:
    return TicketService(db).reopen_ticket(current_user, ticket_id, payload)


@router.post(
    "/{ticket_id}/attachments",
    response_model=AttachmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a validated file attachment to a ticket",
)
async def upload_attachment(
    ticket_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AttachmentResponse:
    attachment = await TicketService(db).upload_attachment(current_user, ticket_id, file)
    return AttachmentResponse.model_validate(attachment)


@router.get(
    "/{ticket_id}/attachments/{attachment_id}/download",
    summary="Download a ticket attachment (authorized users only)",
)
def download_attachment(
    ticket_id: int,
    attachment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    attachment = TicketService(db).get_attachment_for_download(
        current_user, ticket_id, attachment_id
    )
    return FileResponse(
        path=attachment.storage_path,
        media_type=attachment.content_type,
        filename=attachment.original_filename,
    )
