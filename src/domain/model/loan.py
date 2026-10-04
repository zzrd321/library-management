"""借阅记录聚合根（BR-002、BR-005、BR-012、BR-015、BR-017）。

依据：specs/05-domain-model.md §3.10；specs/02-requirements.md BR-017（自然日）、Q9（不顺延）。
id 由 T-03 Repository 在 save 时分配（AUTOINCREMENT），本层不生成 id。
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from src.domain.common.enums import LoanStatus, Role
from src.domain.common.errors import ValidationError


class Loan:
    def __init__(
        self,
        id: Optional[int],
        reader_id: int,
        item_id: int,
        borrowed_at: date,
        due_date: date,
        returned_at: Optional[date],
        operator_id: int,
        operator_role: Role,
        status: LoanStatus = LoanStatus.ACTIVE,
    ) -> None:
        self._id = id
        self._reader_id = reader_id
        self._item_id = item_id
        self._borrowed_at = borrowed_at
        self._due_date = due_date
        self._returned_at = returned_at
        self._operator_id = operator_id
        self._operator_role = operator_role
        self._status = status

    # 约束：T-04 实现 BorrowPolicy 时必须暴露 loan_days: int 属性，
    # 供本 Loan.create 通过 policy.loan_days 计算应还日期（鸭子类型，模型层不 import policy 包）。
    @classmethod
    def create(cls, reader, item, policy, today: date, operator_id: int, operator_role: Role) -> "Loan":
        """工厂方法：借出日期 = today，应还日期 = today + policy.loan_days（自然日）。"""
        due_date = today + timedelta(days=policy.loan_days)
        return cls(
            id=None,  # 由 T-03 Repository 分配
            reader_id=reader.id,
            item_id=item.id,
            borrowed_at=today,
            due_date=due_date,
            returned_at=None,
            operator_id=operator_id,
            operator_role=operator_role,
            status=LoanStatus.ACTIVE,
        )

    # ---- 属性 ----
    @property
    def id(self) -> Optional[int]:
        return self._id

    @property
    def reader_id(self) -> int:
        return self._reader_id

    @property
    def item_id(self) -> int:
        return self._item_id

    @property
    def borrowed_at(self) -> date:
        return self._borrowed_at

    @property
    def due_date(self) -> date:
        return self._due_date

    @property
    def returned_at(self) -> Optional[date]:
        return self._returned_at

    @property
    def operator_id(self) -> int:
        return self._operator_id

    @property
    def operator_role(self) -> Role:
        return self._operator_role

    @property
    def status(self) -> LoanStatus:
        return self._status

    # ---- 行为 ----
    def is_overdue(self, on_date: date) -> bool:
        return self._status == LoanStatus.ACTIVE and self._due_date < on_date

    def overdue_days(self, return_date: date) -> int:
        """逾期天数（自然日，不足一天不计，BR-017）。"""
        return max(0, (return_date - self._due_date).days)

    def return_item(self, return_date: date, operator) -> None:
        """归还：设置 returned_at 与 status = RETURNED；已归还不得重复归还。"""
        if self._status == LoanStatus.RETURNED:
            raise ValidationError("loan already returned")
        if operator is None:
            raise ValueError("return operator is required")
        self._returned_at = return_date
        self._status = LoanStatus.RETURNED
