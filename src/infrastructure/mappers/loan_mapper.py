"""LoanORM ↔ Loan 双向转换（无继承，直接映射）。

依据：specs/13-database-design.md §2.7。
MySQL 适配（T07）：borrowed_at / due_date / returned_at 为 DATE 列，与实体的 date
直接互转；returned_at NULL ↔ None。created_at 不在领域实体中，本 Mapper 不写该列
（由 Repository 注入 Clock）。
"""

from __future__ import annotations

from src.domain.common.enums import LoanStatus, Role
from src.domain.model import Loan
from src.infrastructure.orm_models.loan import LoanORM


def to_domain(orm: LoanORM) -> Loan:
    return Loan(
        id=orm.id,
        reader_id=orm.reader_id,
        item_id=orm.item_id,
        borrowed_at=orm.borrowed_at,
        due_date=orm.due_date,
        returned_at=orm.returned_at,
        operator_id=orm.operator_id,
        operator_role=Role(orm.operator_role),
        status=LoanStatus(orm.status),
    )


def to_orm(loan: Loan) -> LoanORM:
    return LoanORM(
        id=loan.id,
        reader_id=loan.reader_id,
        item_id=loan.item_id,
        borrowed_at=loan.borrowed_at,
        due_date=loan.due_date,
        returned_at=loan.returned_at,
        status=loan.status.value,
        operator_id=loan.operator_id,
        operator_role=loan.operator_role.value,
    )
