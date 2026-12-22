from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ConflictException, NotFoundException
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import require_admin
from app.models.category import TicketCategory
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.category_repository import CategoryRepository
from app.schemas.category import (
    CategoryCreateRequest,
    CategoryResponse,
    CategoryUpdateRequest,
)
from app.utils.validators import slugify

router = APIRouter()


@router.get(
    "",
    response_model=list[CategoryResponse],
    summary="List ticket categories",
)
def list_categories(
    include_inactive: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CategoryResponse]:
    show_inactive = include_inactive and current_user.role == UserRole.ADMIN
    categories = CategoryRepository(db).list_categories(include_inactive=show_inactive)
    return [CategoryResponse.model_validate(c) for c in categories]


@router.post(
    "",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new ticket category (Admin only)",
)
def create_category(
    payload: CategoryCreateRequest,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> CategoryResponse:
    repo = CategoryRepository(db)
    slug = slugify(payload.name)
    if repo.get_by_name_or_slug(payload.name, slug):
        raise ConflictException("A category with this name already exists")

    category = TicketCategory(
        name=payload.name.strip(),
        slug=slug,
        description=payload.description.strip() if payload.description else None,
        default_sla_hours=payload.default_sla_hours,
        is_active=True,
    )
    return CategoryResponse.model_validate(repo.create(category))


@router.patch(
    "/{category_id}",
    response_model=CategoryResponse,
    summary="Update a ticket category (Admin only)",
)
def update_category(
    category_id: int,
    payload: CategoryUpdateRequest,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> CategoryResponse:
    repo = CategoryRepository(db)
    category = repo.get_by_id(category_id)
    if not category:
        raise NotFoundException("Category not found")

    if payload.name is not None:
        new_name = payload.name.strip()
        new_slug = slugify(new_name)
        existing = repo.get_by_name_or_slug(new_name, new_slug)
        if existing and existing.id != category.id:
            raise ConflictException("Another category already uses this name")
        category.name = new_name
        category.slug = new_slug

    if payload.description is not None:
        category.description = payload.description.strip() or None
    if payload.default_sla_hours is not None:
        category.default_sla_hours = payload.default_sla_hours
    if payload.is_active is not None:
        category.is_active = payload.is_active

    return CategoryResponse.model_validate(repo.save(category))
