"""LibrarianRepository 实现（SQLAlchemy）。

偏离④（T-12）：补齐 T-03b 遗漏的 Librarian 持久化。
事务边界（C 约束）：本实现不主动 commit / rollback，Session 由应用服务层注入。
时钟边界：created_at 经 Clock 注入（mapper 不写该列，同其他 staff mapper）。
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import select

from src.domain.model.staff import Librarian
from src.domain.repository.librarian_repository import LibrarianRepository
from src.infrastructure.clock import Clock
from src.infrastructure.mappers import to_domain_librarian, to_orm_librarian
from src.infrastructure.orm_models.librarian import LibrarianORM
from ._base import persist


class LibrarianRepositoryImpl(LibrarianRepository):
    def __init__(self, session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get_by_staff_no(self, staff_no: str) -> "Optional[Librarian]":
        orm = self._session.execute(
            select(LibrarianORM).where(
                LibrarianORM.staff_no == staff_no,
                LibrarianORM.deleted == 0,
            )
        ).scalar_one_or_none()
        return to_domain_librarian(orm) if orm is not None else None

    def save(self, librarian: Librarian) -> Librarian:
        orm = to_orm_librarian(librarian)
        # created_at 不在领域实体，归 Clock 注入（A 约束）；仅新增时写入。
        if not orm.created_at:
            orm.created_at = self._clock.now().isoformat()
        persistent = persist(self._session, orm, LibrarianORM)
        return to_domain_librarian(persistent)
