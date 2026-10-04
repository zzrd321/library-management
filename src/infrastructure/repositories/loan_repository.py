"""LoanRepository 实现（SQLAlchemy）。

依据：specs/13-database-design.md §2.7；T-03b 计划 A 约束（created_at 注入）、B 约束（loans 无 deleted）。
关键：Loan 领域实体无 created_at 字段，loan_mapper.to_orm 不写该列 →
本 Repository 在 to_orm 后直接对 ORM 对象注入 clock.now().isoformat()（String(19)）。
"时间戳注入发生在 ORM 层，不在领域层"。
borrowed_at / due_date 由领域实体持有，保留原值（T-03b A 约束）。
事务边界（C 约束）：不 commit/rollback。
"""

from __future__ import annotations

from datetime import date
from typing import List, Optional

from sqlalchemy.orm import Session

from src.domain.model import Loan
from src.domain.repository.loan_repository import LoanRepository
from src.infrastructure.clock import Clock
from src.infrastructure.mappers import loan_to_domain, loan_to_orm
from src.infrastructure.orm_models.loan import LoanORM
from ._base import persist


class LoanRepositoryImpl(LoanRepository):
    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get_by_id(self, loan_id: int) -> Optional[Loan]:
        orm = self._session.query(LoanORM).filter_by(id=loan_id).first()
        return loan_to_domain(orm) if orm else None

    def find_active_by_reader(self, reader_id: int) -> List[Loan]:
        orms = (
            self._session.query(LoanORM)
            .filter_by(reader_id=reader_id, status="ACTIVE")
            .all()
        )
        return [loan_to_domain(orm) for orm in orms]

    def find_by_reader(self, reader_id: int) -> List[Loan]:
        """读者全部借阅记录（含在借与已归还历史，不过滤 status）。

        偏离①（T-11）：T-02c 接口设计缺该方法，属实现缺陷；specs/09-design-model
        §3.4 明确 UC-013 需"含在借与已归还历史"，故补齐（同 T-09 修正 CHECK 约束先例）。
        """
        orms = (
            self._session.query(LoanORM)
            .filter_by(reader_id=reader_id)
            .all()
        )
        return [loan_to_domain(orm) for orm in orms]

    def find_overdue_by_reader(self, reader_id: int, today: date) -> List[Loan]:
        orms = (
            self._session.query(LoanORM)
            .filter_by(reader_id=reader_id, status="ACTIVE")
            .filter(LoanORM.due_date < today.isoformat())
            .all()
        )
        return [loan_to_domain(orm) for orm in orms]

    def save(self, loan: Loan) -> Loan:
        orm = loan_to_orm(loan)
        # 方案 A：领域实体无 created_at，直接在 ORM 层注入（String(19) datetime）。
        if not orm.created_at:
            orm.created_at = self._clock.now().isoformat()
        persistent = persist(self._session, orm, LoanORM)
        return loan_to_domain(persistent)
