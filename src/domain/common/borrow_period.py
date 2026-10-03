"""借阅期限值对象（天数，>0）。

依据：specs/05-domain-model.md §4（BorrowPeriod）；BR-002（期限）。
"""

from __future__ import annotations

from datetime import timedelta

from src.domain.common.errors import ValidationError


class BorrowPeriod:
    __slots__ = ("_days",)

    def __init__(self, days: int) -> None:
        if not isinstance(days, int) or isinstance(days, bool):
            raise ValidationError("borrow period days must be a positive integer")
        if days <= 0:
            raise ValidationError("borrow period days must be greater than 0")
        self._days = days

    def days(self) -> int:
        return self._days

    def as_timedelta(self) -> timedelta:
        return timedelta(days=self._days)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BorrowPeriod):
            return NotImplemented
        return self._days == other._days

    def __hash__(self) -> int:
        return hash(self._days)

    def __repr__(self) -> str:
        return f"BorrowPeriod({self._days} days)"
