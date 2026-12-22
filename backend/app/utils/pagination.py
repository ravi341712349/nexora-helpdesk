import math

from app.schemas.common import PaginationMeta


def normalize_pagination(page: int, page_size: int) -> tuple[int, int]:
    safe_page = max(1, page)
    safe_size = max(1, min(page_size, 100))
    offset = (safe_page - 1) * safe_size
    return offset, safe_size


def build_pagination_meta(page: int, page_size: int, total: int) -> PaginationMeta:
    safe_page = max(1, page)
    safe_size = max(1, min(page_size, 100))
    total_pages = math.ceil(total / safe_size) if total > 0 else 0
    return PaginationMeta(
        page=safe_page,
        page_size=safe_size,
        total=total,
        total_pages=total_pages,
    )
