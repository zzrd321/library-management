"""统计应用服务（T20）。

依据：`docs/api/T10-接口契约-v1.md` §5.9；`docs/team/D-D1-接口适配层草案.md` §2。

安全口径（G-12e）：READER 访问任何 `/stats/*` 一律 403，不把全馆数据下发给读者。
数据源：ORM 聚合（不使用 A 的视图；团队文档裁决视图为二期）。
"""

from __future__ import annotations

from src.application.errors import PermissionDeniedError
from src.domain.common.enums import Role
from src.domain.common.errors import ValidationError
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.stats_query_repository import StatsQueryRepository


class StatsService:
    def __init__(self, session, clock: Clock) -> None:
        self._clock = clock
        self._query = StatsQueryRepository(session)

    def overview(self, operator_role: Role) -> dict:
        self._require_manager(operator_role)
        data = self._query.overview(self._clock.today())
        data["generated_at"] = self._clock.now().isoformat(timespec="seconds")
        return data

    def trend(self, operator_role: Role, days: int = 30) -> list[dict]:
        self._require_manager(operator_role)
        if not 1 <= days <= 365:
            raise ValidationError("days must be between 1 and 365")
        return self._query.trend(days, self._clock.today())

    def top_books(self, operator_role: Role, limit: int = 10) -> list[dict]:
        self._require_manager(operator_role)
        if not 1 <= limit <= 100:
            raise ValidationError("limit must be between 1 and 100")
        return self._query.top_books(limit)

    def categories(self, operator_role: Role) -> list[dict]:
        self._require_manager(operator_role)
        return self._query.categories()

    def overdue(self, operator_role: Role, limit: int = 10) -> list[dict]:
        self._require_manager(operator_role)
        if not 1 <= limit <= 100:
            raise ValidationError("limit must be between 1 and 100")
        return self._query.overdue(limit, self._clock.today())

    @staticmethod
    def _require_manager(operator_role: Role) -> None:
        if operator_role not in (Role.LIBRARIAN, Role.SYSTEM_ADMIN):
            raise PermissionDeniedError("only LIBRARIAN or SYSTEM_ADMIN can view statistics")
