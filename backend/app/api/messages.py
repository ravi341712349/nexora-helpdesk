from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.message import MessageCreateRequest, MessageResponse
from app.services.message_service import MessageService

router = APIRouter()


@router.get(
    "/{ticket_id}/messages",
    response_model=list[MessageResponse],
    summary="List ticket conversation messages (internal notes hidden from customers)",
)
def list_ticket_messages(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MessageResponse]:
    return MessageService(db).list_messages(current_user, ticket_id)


@router.post(
    "/{ticket_id}/messages",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Post a public reply or staff-only internal note",
)
def create_ticket_message(
    ticket_id: int,
    payload: MessageCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    return MessageService(db).add_message(current_user, ticket_id, payload)
