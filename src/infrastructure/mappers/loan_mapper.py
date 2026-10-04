"""LoanORM ↔ Loan 双向转换（无继承，直接映射）。

依据：specs/13-database-design.md §2.7。borrowed_at / due_date / returned_at 为 date；
returned_at NULL ↔ None。created_at 不在领域实体中，本 Mapper 不写该列
（由 T-03b Repository 注入 Clock，D-defaults-A）。
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from src.domain.common.enums import LoanStatus, Role
from src.domain.model import Loan
from src.infrastructure.orm_models.loan import LoanORM


def to_domain(orm: LoanORM) -> Loan:
    return Loan(
        id=orm.id,
        reader_id=orm.reader_id,
        item_id=orm.item_id,
        borrowed_at=date.fromisoformat(orm.borrowed_at),
        due_date=date.fromisoformat(orm.due_date),
        returned_at=date.fromisoformat(orm.returned_at) if orm.returned_at else None,
        operator_id=orm.operator_id,
        operator_role=Role(orm.operator_role),
        status=LoanStatus(orm.status),
    )


def to_orm(loan: Loan) -> LoanORM:
    return LoanORM(
        id=loan.id,
        reader_id=loan.reader_id,
        item_id=loan.item_id,
        borrowed_at=loan.borrowed_at.isoformat(),
        due_date=loan.due_date.isoformat(),
        returned_at=loan.returned_at.isoformat() if loan.returned_at else None,
        status=loan.status.value,
        operator_id=loan.operator_id,
        operator_role=loan.operator_role.value,
    )
