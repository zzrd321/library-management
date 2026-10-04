"""借阅规则策略对象（BR-002、FR-016）。

依据：specs/05-domain-model.md §3.13；specs/02-requirements.md BR-002（额度与期限矩阵）。
BorrowPolicy 是「策略对象」，不是聚合根：无 id / deleted / version 字段。
对外暴露 ``loan_days: int``（鸭子类型约定），供 ``Loan.create`` 计算应还日期
（见 src/domain/model/loan.py 的注释约束）。
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from src.domain.common.enums import ReaderCategory
from src.domain.common.errors import ValidationError


class BorrowPolicy:
    def __init__(
        self,
        category: ReaderCategory,
        max_books: int,
        loan_days: int,
        updated_at: datetime | None = None,
    ) -> None:
        if not isinstance(category, ReaderCategory):
            raise ValidationError("category must be a ReaderCategory enum member")
        # bool 是 int 子类，需先行排除，避免真值被当作正整数通过
        if isinstance(max_books, bool) or not isinstance(max_books, int) or max_books <= 0:
            raise ValidationError("max_books must be a positive integer")
        if isinstance(loan_days, bool) or not isinstance(loan_days, int) or loan_days <= 0:
            raise ValidationError("loan_days must be a positive integer")
        self._category = category
        self._max_books = max_books
        self._loan_days = loan_days
        self._updated_at = updated_at

    # ---- 属性（只读） ----
    @property
    def category(self) -> ReaderCategory:
        return self._category

    @property
    def max_books(self) -> int:
        return self._max_books

    @property
    def loan_days(self) -> int:
        """借期天数（int，鸭子类型约定：Loan.create 读取此属性）。"""
        return self._loan_days

    @property
    def updated_at(self) -> datetime | None:
        return self._updated_at

    # ---- 行为 ----
    def within_limit(self, current_count: int) -> bool:
        """当前已借数量是否仍在额度内。"""
        return current_count < self._max_books

    def due_date_from(self, borrow_date: date) -> date:
        """按自然日计算应还日期：borrow_date + loan_days。"""
        return borrow_date + timedelta(days=self._loan_days)

    def __repr__(self) -> str:
        return (
            f"BorrowPolicy(category={self._category.value}, "
            f"max_books={self._max_books}, loan_days={self._loan_days})"
        )
