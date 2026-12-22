from typing import Optional

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.enums import UserRole
from app.models.user import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: int) -> Optional[User]:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> Optional[User]:
        stmt = select(User).where(func.lower(User.email) == email.strip().lower())
        return self.db.scalar(stmt)

    def create(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def save(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def list_users(
        self,
        *,
        role: Optional[UserRole] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[User], int]:
        filters = []
        if role is not None:
            filters.append(User.role == role)
        if is_active is not None:
            filters.append(User.is_active == is_active)
        if search:
            term = f"%{search.strip()}%"
            filters.append(
                or_(
                    User.full_name.ilike(term),
                    User.email.ilike(term),
                    User.department.ilike(term),
                )
            )

        count_stmt = select(func.count(User.id))
        data_stmt = select(User).order_by(User.created_at.desc()).offset(offset).limit(limit)

        if filters:
            count_stmt = count_stmt.where(*filters)
            data_stmt = data_stmt.where(*filters)

        total = int(self.db.scalar(count_stmt) or 0)
        items = list(self.db.scalars(data_stmt).all())
        return items, total

    def list_active_agents(self) -> list[User]:
        stmt = (
            select(User)
            .where(User.role.in_([UserRole.AGENT, UserRole.ADMIN]), User.is_active.is_(True))
            .order_by(User.full_name.asc())
        )
        return list(self.db.scalars(stmt).all())

    def count_by_role(self, role: UserRole) -> int:
        stmt = select(func.count(User.id)).where(User.role == role)
        return int(self.db.scalar(stmt) or 0)
