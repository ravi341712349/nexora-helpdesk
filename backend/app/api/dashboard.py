from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import require_roles, require_staff
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.dashboard import AgentDashboardResponse, CustomerDashboardResponse
from app.services.dashboard_service import DashboardService

router = APIRouter()


@router.get(
    "/customer",
    response_model=CustomerDashboardResponse,
    summary="Customer ticket overview metrics",
)
def customer_dashboard(
    current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
) -> CustomerDashboardResponse:
    return DashboardService(db).get_customer_dashboard(current_user)


@router.get(
    "/agent",
    response_model=AgentDashboardResponse,
    summary="Support agent queue and workload metrics",
)
def agent_dashboard(
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AgentDashboardResponse:
    return DashboardService(db).get_agent_dashboard(current_user)
