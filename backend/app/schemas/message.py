from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.user import UserSummary


class MessageCreateRequest(BaseModel):
    body: str = Field(..., min_length=1, max_length=10000)
    is_internal: bool = False


class AttachmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    message_id: Optional[int] = None
    original_filename: str
    content_type: str
    file_size_bytes: int
    uploaded_by_id: int
    created_at: datetime


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    sender_id: int
    sender: UserSummary
    body: str
    is_internal: bool
    created_at: datetime
    updated_at: datetime
    attachments: list[AttachmentResponse] = []


class ActivityLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    actor_id: Optional[int] = None
    actor: Optional[UserSummary] = None
    action: str
    field_name: Optional[str] = None
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    description: str
    created_at: datetime
