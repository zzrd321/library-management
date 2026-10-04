"""罚款查询应用服务（FR-015 查询部分）。

依据：specs/09-design-model.md §3.8（UC-015 独立查询）；specs/14-api-spec.md §2.6。
只读场景：查询某读者未缴（UNPAID）罚款。权限校验在应用服务层（BR-016 / NFR-003）。
无事务、无 commit。
"""

from __future__ import annotations

from typing import List

from sqlalchemy.orm import Session

from src.application.errors import PermissionDeniedError
from src.domain.common.enums import Role
from src.domain.common.errors import EntityNotFoundError
from src.domain.model import FineRecord
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.fine_record_repository import (
    FineRecordRepositoryImpl,
)
from src.infrastructure.repositories.reader_repository import ReaderRepositoryImpl


class FineService:
    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock
        self._fine_record_repo = FineRecordRepositoryImpl(session, clock)
        self._reader_repo = ReaderRepositoryImpl(session, clock)

    def list_unpaid(
        self,
        operator_id: int,
        operator_role: Role,
        reader_id: int,
    ) -> List[FineRecord]:
        """查询未缴罚款（FR-015 查询部分）。

        1. require_role(LIBRARIAN | SYSTEM_ADMIN)
        2. 加载 Reader（不存在 → EntityNotFoundError → 404）
        3. 返回 find_unpaid_by_reader(reader_id)
        只读，无 commit。
        """
        if operator_role not in (Role.LIBRARIAN, Role.SYSTEM_ADMIN):
            raise PermissionDeniedError(
                "only LIBRARIAN or SYSTEM_ADMIN can query fines"
            )

        reader = self._reader_repo.get_by_id(reader_id)
        if reader is None:
            raise EntityNotFoundError(f"reader {reader_id} not found")

        return self._fine_record_repo.find_unpaid_by_reader(reader_id)
