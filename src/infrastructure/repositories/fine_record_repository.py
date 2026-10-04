"""FineRecordRepository 实现（SQLAlchemy）。

依据：specs/13-database-design.md §2.11；T-03b 计划 A 约束（created_at 注入）、B 约束（fine_records 无 deleted）。
FineRecord 领域实体持有 created_at（Optional[date]，可空）：mapper 在实体有值时透传，
为 None 时由本 Repository 注入 clock.today().isoformat()（String(10)）。
"时间戳注入发生在 ORM 层，不在领域层"。事务边界（C 约束）：不 commit/rollback。
"""

from __future__ import annotations

from typing import List, Optional

from sqlalchemy.orm import Session

from src.domain.model import FineRecord
from src.domain.repository.fine_record_repository import FineRecordRepository
from src.infrastructure.clock import Clock
from src.infrastructure.mappers import fine_record_to_domain, fine_record_to_orm
from src.infrastructure.orm_models.fine_record import FineRecordORM
from ._base import persist


class FineRecordRepositoryImpl(FineRecordRepository):
    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get_by_id(self, fine_id: int) -> Optional[FineRecord]:
        orm = self._session.query(FineRecordORM).filter_by(id=fine_id).first()
        return fine_record_to_domain(orm) if orm else None

    def find_by_loan(self, loan_id: int) -> Optional[FineRecord]:
        orm = self._session.query(FineRecordORM).filter_by(loan_id=loan_id).first()
        return fine_record_to_domain(orm) if orm else None

    def find_unpaid_by_reader(self, reader_id: int) -> List[FineRecord]:
        orms = (
            self._session.query(FineRecordORM)
            .filter_by(reader_id=reader_id, status="UNPAID")
            .all()
        )
        return [fine_record_to_domain(orm) for orm in orms]

    def save(self, record: FineRecord) -> FineRecord:
        orm = fine_record_to_orm(record)
        # 实体 created_at 为 None 时注入（String(10) 日期）；有值则保留（mapper 已写入）。
        if not orm.created_at:
            orm.created_at = self._clock.today().isoformat()
        persistent = persist(self._session, orm, FineRecordORM)
        return fine_record_to_domain(persistent)
