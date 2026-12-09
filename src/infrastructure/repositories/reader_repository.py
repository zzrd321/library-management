"""ReaderRepository 实现（SQLAlchemy）。

依据：specs/13-database-design.md §2.1、§7.3（STI）；T-03b 计划 B 约束（逻辑删除过滤 deleted=0）。
registered_at 由领域实体必填持有（ReaderFactory 经 Clock 注入），mapper 直接读取，本层无需注入。
事务边界（C 约束）：不 commit/rollback，Session 由应用服务层注入。
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from src.domain.model import Reader
from src.domain.repository.reader_repository import ReaderRepository
from src.infrastructure.clock import Clock
from src.infrastructure.mappers import reader_to_domain, reader_to_orm
from src.infrastructure.orm_models.reader import ReaderORM
from ._base import persist


class ReaderRepositoryImpl(ReaderRepository):
    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get_by_id(self, reader_id: int) -> Optional[Reader]:
        orm = (
            self._session.query(ReaderORM)
            .filter_by(id=reader_id, deleted=0)
            .first()
        )
        return reader_to_domain(orm) if orm else None

    def find_by_reader_no(self, reader_no: str) -> Optional[Reader]:
        orm = (
            self._session.query(ReaderORM)
            .filter_by(reader_no=reader_no, deleted=0)
            .first()
        )
        return reader_to_domain(orm) if orm else None

    def exists_by_reader_no(self, reader_no: str) -> bool:
        return (
            self._session.query(ReaderORM.id)
            .filter_by(reader_no=reader_no, deleted=0)
            .first()
            is not None
        )

    def save(self, reader: Reader) -> Reader:
        orm = reader_to_orm(reader)
        if orm.id is not None:
            existing = self._session.get(ReaderORM, orm.id)
            if existing is not None:
                # 认证列不随资料编辑变化：to_orm 不含 password_hash，
                # persist 会按列覆盖，若不显式回填会把口令清空（T11 登录失败）。
                orm.password_hash = existing.password_hash
        persistent = persist(self._session, orm, ReaderORM)
        return reader_to_domain(persistent)
