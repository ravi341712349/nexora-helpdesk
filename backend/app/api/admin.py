from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.permissions import require_admin
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.common import PaginatedResponse
from app.schemas.dashboard import AdminAnalyticsResponse, AdminDashboardResponse
from app.schemas.user import (
    AdminCreateAgentRequest,
    AdminUserUpdateRequest,
    AgentWorkloadResponse,
    UserResponse,
)
from app.services.auth_service import AuthService
from app.services.dashboard_service import DashboardService
from app.utils.pagination import build_pagination_meta, normalize_pagination

router = APIRouter()


@router.get(
    "/dashboard",
    response_model=AdminDashboardResponse,
    summary="Admin overview metrics from database records",
)
def admin_dashboard(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminDashboardResponse:
    return DashboardService(db).get_admin_dashboard()


@router.get(
    "/analytics",
    response_model=AdminAnalyticsResponse,
    summary="Admin analytics and agent performance metrics",
)
def admin_analytics(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminAnalyticsResponse:
    return DashboardService(db).get_admin_analytics()


@router.get(
    "/users",
    response_model=PaginatedResponse[UserResponse],
    summary="List and search all users (Admin only)",
)
def list_users(
    role: Optional[UserRole] = Query(default=None),
    is_active: Optional[bool] = Query(default=None),
    search: Optional[str] = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PaginatedResponse[UserResponse]:
    offset, safe_size = normalize_pagination(page, page_size)
    users, total = UserRepository(db).list_users(
        role=role,
        is_active=is_active,
        search=search,
        offset=offset,
        limit=safe_size,
    )
    return PaginatedResponse(
        items=[UserResponse.model_validate(u) for u in users],
        meta=build_pagination_meta(page, safe_size, total),
    )


@router.patch(
    "/users/{user_id}",
    response_model=UserResponse,
    summary="Update user role, department, or active status (Admin only)",
)
def update_user(
    user_id: int,
    payload: AdminUserUpdateRequest,
    actor: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> UserResponse:
    updated = AuthService(db).update_user_admin(actor, user_id, payload)
    return UserResponse.model_validate(updated)


@router.get(
    "/agents",
    response_model=list[AgentWorkloadResponse],
    summary="List support agents and their active workloads (Admin only)",
)
def list_agents(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AgentWorkloadResponse]:
    return DashboardService(db).get_agent_workloads()


@router.post(
    "/agents",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Provision a new support agent account (Admin only)",
)
def create_agent(
    payload: AdminCreateAgentRequest,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> UserResponse:
    agent = AuthService(db).create_agent(payload)
    return UserResponse.model_validate(agent)
