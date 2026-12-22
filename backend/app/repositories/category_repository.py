from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.category import TicketCategory


class CategoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, category_id: int) -> Optional[TicketCategory]:
        return self.db.get(TicketCategory, category_id)

    def get_by_name_or_slug(self, name: str, slug: str) -> Optional[TicketCategory]:
        stmt = select(TicketCategory).where(
            (func.lower(TicketCategory.name) == name.strip().lower())
            | (func.lower(TicketCategory.slug) == slug.strip().lower())
        )
        return self.db.scalar(stmt)

    def list_categories(self, *, include_inactive: bool = False) -> list[TicketCategory]:
        stmt = select(TicketCategory).order_by(TicketCategory.name.asc())
        if not include_inactive:
            stmt = stmt.where(TicketCategory.is_active.is_(True))
        return list(self.db.scalars(stmt).all())

    def create(self, category: TicketCategory) -> TicketCategory:
        self.db.add(category)
        self.db.commit()
        self.db.refresh(category)
        return category

    def save(self, category: TicketCategory) -> TicketCategory:
        self.db.add(category)
        self.db.commit()
        self.db.refresh(category)
        return category
