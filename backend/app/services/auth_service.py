from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    ConflictException,
    ForbiddenException,
    NotFoundException,
    UnauthorizedException,
)
from app.core.security import create_access_token, hash_password, verify_password
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import (
    AdminCreateAgentRequest,
    AdminUserUpdateRequest,
    TokenResponse,
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
    UserResponse,
)


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)

    def register_customer(self, payload: UserRegisterRequest) -> TokenResponse:
        existing = self.users.get_by_email(payload.email)
        if existing:
            raise ConflictException("An account with this email already exists")

        user = User(
            full_name=payload.full_name,
            email=payload.email,
            password_hash=hash_password(payload.password),
            role=UserRole.CUSTOMER,  # Public registration always creates CUSTOMER
            phone=payload.phone,
            is_active=True,
            last_login_at=datetime.now(timezone.utc),
        )
        user = self.users.create(user)
        return self._build_token_response(user)

    def login(self, payload: UserLoginRequest) -> TokenResponse:
        user = self.users.get_by_email(payload.email)
        if not user or not verify_password(payload.password, user.password_hash):
            raise UnauthorizedException("Invalid email or password")

        if not user.is_active:
            raise ForbiddenException("Your account has been deactivated. Contact an administrator.")

        user.last_login_at = datetime.now(timezone.utc)
        user = self.users.save(user)
        return self._build_token_response(user)

    def update_profile(self, user: User, payload: UserProfileUpdateRequest) -> User:
        if payload.full_name is not None:
            user.full_name = payload.full_name
        if payload.phone is not None:
            user.phone = payload.phone.strip() or None
        if payload.department is not None:
            user.department = payload.department.strip() or None
        return self.users.save(user)

    def create_agent(self, payload: AdminCreateAgentRequest) -> User:
        existing = self.users.get_by_email(payload.email)
        if existing:
            raise ConflictException("A user with this email already exists")

        agent = User(
            full_name=payload.full_name,
            email=payload.email,
            password_hash=hash_password(payload.password),
            role=UserRole.AGENT,
            department=payload.department.strip() if payload.department else "Customer Support",
            phone=payload.phone.strip() if payload.phone else None,
            is_active=True,
        )
        return self.users.create(agent)

    def update_user_admin(
        self,
        actor: User,
        target_user_id: int,
        payload: AdminUserUpdateRequest,
    ) -> User:
        user = self.users.get_by_id(target_user_id)
        if not user:
            raise NotFoundException("User not found")

        if user.id == actor.id and payload.is_active is False:
            raise ForbiddenException("You cannot deactivate your own admin account")

        if user.id == actor.id and payload.role is not None and payload.role != UserRole.ADMIN:
            raise ForbiddenException("You cannot remove your own admin role")

        if payload.full_name is not None:
            user.full_name = payload.full_name.strip()
        if payload.department is not None:
            user.department = payload.department.strip() or None
        if payload.phone is not None:
            user.phone = payload.phone.strip() or None
        if payload.role is not None:
            user.role = payload.role
        if payload.is_active is not None:
            user.is_active = payload.is_active

        return self.users.save(user)

    def _build_token_response(self, user: User) -> TokenResponse:
        token = create_access_token(subject=user.id, role=user.role.value)
        return TokenResponse(
            access_token=token,
            token_type="bearer",
            expires_in=settings.access_token_expire_minutes * 60,
            user=UserResponse.model_validate(user),
        )
