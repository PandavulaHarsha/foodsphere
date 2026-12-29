"""Splits long lists into pages."""
from math import ceil

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session


def paginate(db: Session, query: Select, page: int, page_size: int) -> tuple[list, int, int]:
    """The rows on one page, the number of rows in all pages and the number of pages."""
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    rows = list(db.scalars(query.offset((page - 1) * page_size).limit(page_size)))
    return rows, total, ceil(total / page_size)
