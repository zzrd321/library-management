"""系统时钟抽象（基础设施层）。

依据：specs/09-design-model.md §2.6（系统日期/时间注入）；specs/07-architecture.md §2.4。
领域层通过 ``Clock`` 接口获取当前日期/时间，使 due_date 计算、逾期与保留期逻辑可在测试中确定性注入。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, datetime


class Clock(ABC):
    """当前系统日期/时间的抽象接口。"""

    @abstractmethod
    def today(self) -> date:
        """返回当前日期。"""
        raise NotImplementedError

    @abstractmethod
    def now(self) -> datetime:
        """返回当前日期时间。"""
        raise NotImplementedError


class SystemClock(Clock):
    """基于运行环境的真实时钟。"""

    def today(self) -> date:
        return date.today()

    def now(self) -> datetime:
        return datetime.now()


class FixedClock(Clock):
    """固定时钟，供测试注入确定性的系统日期/时间。"""

    def __init__(self, today: date, now: datetime | None = None) -> None:
        self._today = today
        self._now = (
            now if now is not None else datetime(today.year, today.month, today.day)
        )

    def today(self) -> date:
        return self._today

    def now(self) -> datetime:
        return self._now
