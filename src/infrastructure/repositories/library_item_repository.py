"""LibraryItemRepository 实现（SQLAlchemy）。

依据：specs/13-database-design.md §2.6、§4（uq 部分索引）、§5.3（状态条件更新）、§6（并发控制）；
T-03b 计划 B 约束（deleted=0 过滤）、D 约束（try_mark_borrowed 乐观锁）。
事务边界（C 约束）：不 commit/rollback。try_mark_borrowed 采用状态条件 UPDATE，
返回 affected_rows > 0（True=借出成功；False=并发冲突，由 T-08 抛 ConcurrencyConflictError）。
UPDATE 绕过 Unit of Work，执行后 expire_all 全量失效（建议 1），确保后续 get_by_id 从库重读。
"""

from __future__ import annotations

from typing import List, Optional

from sqlalchemy import or_, update
from sqlalchemy.orm import Session

from src.domain.model import LibraryItem
from src.domain.repository.library_item_repository import LibraryItemRepository
from src.infrastructure.clock import Clock
from src.infrastructure.mappers import library_item_to_domain, library_item_to_orm
from src.infrastructure.orm_models.library_item import LibraryItemORM
from ._base import persist


class LibraryItemRepositoryImpl(LibraryItemRepository):
    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get_by_id(self, item_id: int) -> Optional[LibraryItem]:
        orm = (
            self._session.query(LibraryItemORM)
            .filter_by(id=item_id, deleted=0)
            .first()
        )
        return library_item_to_domain(orm) if orm else None

    def get_by_barcode(self, barcode: str) -> Optional[LibraryItem]:
        orm = (
            self._session.query(LibraryItemORM)
            .filter_by(barcode=barcode, deleted=0)
            .first()
        )
        return library_item_to_domain(orm) if orm else None

    def exists_by_barcode(self, barcode: str) -> bool:
        return (
            self._session.query(LibraryItemORM.id)
            .filter_by(barcode=barcode, deleted=0)
            .first()
            is not None
        )

    def find_available_by_title(self, title_id: int) -> List[LibraryItem]:
        orms = (
            self._session.query(LibraryItemORM)
            .filter_by(title_id=title_id, status="AVAILABLE", deleted=0)
            .all()
        )
        return [library_item_to_domain(orm) for orm in orms]

    def save(self, item: LibraryItem) -> LibraryItem:
        orm = library_item_to_orm(item)
        persistent = persist(self._session, orm, LibraryItemORM)
        return library_item_to_domain(persistent)

    def try_mark_borrowed(
        self, item_id: int, expected_version: Optional[int] = None
    ) -> bool:
        """状态条件更新（BR-015 并发控制）。

        WHERE id=:id AND status='AVAILABLE' AND deleted=0
              AND (:expected IS NULL OR version=:expected)
        SET status='BORROWED', version=version+1
        """
        stmt = (
            update(LibraryItemORM)
            .where(
                LibraryItemORM.id == item_id,
                LibraryItemORM.status == "AVAILABLE",
                LibraryItemORM.deleted == 0,
                or_(
                    LibraryItemORM.version == expected_version,
                    expected_version is None,
                ),
            )
            .values(status="BORROWED", version=LibraryItemORM.version + 1)
        )
        result = self._session.execute(stmt)
        self._session.flush()
        # UPDATE 绕过 Unit of Work，全量失效以便后续查询从库重读（建议 1）。
        self._session.expire_all()
        return result.rowcount > 0
