from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import TicketPriority, TicketStatus
from app.schemas.category import CategoryResponse
from app.schemas.message import ActivityLogResponse, AttachmentResponse
from app.schemas.user import UserSummary


class TicketCreateRequest(BaseModel):
    subject: str = Field(..., min_length=4, max_length=200)
    description: str = Field(..., min_length=10, max_length=15000)
    category_id: int = Field(..., gt=0)
    priority: TicketPriority = TicketPriority.MEDIUM

    @field_validator("subject", "description")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()


class TicketUpdateRequest(BaseModel):
    subject: Optional[str] = Field(default=None, min_length=4, max_length=200)
    description: Optional[str] = Field(default=None, min_length=10, max_length=15000)
    category_id: Optional[int] = Field(default=None, gt=0)
    priority: Optional[TicketPriority] = None


class TicketStatusUpdateRequest(BaseModel):
    status: TicketStatus
    note: Optional[str] = Field(default=None, max_length=1000)


class TicketAssignRequest(BaseModel):
    assigned_agent_id: Optional[int] = Field(default=None, gt=0)


class TicketReopenRequest(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=1000)


class TicketListItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_number: str
    subject: str
    customer_id: int
    customer: UserSummary
    assigned_agent_id: Optional[int] = None
    assigned_agent: Optional[UserSummary] = None
    category_id: int
    category: CategoryResponse
    priority: TicketPriority
    status: TicketStatus
    due_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    reopened_count: int
    is_overdue: bool = False
    created_at: datetime
    updated_at: datetime


class TicketDetailResponse(TicketListItemResponse):
    description: str
    attachments: list[AttachmentResponse] = []
    activity_logs: list[ActivityLogResponse] = []
    allowed_next_statuses: list[TicketStatus] = []
