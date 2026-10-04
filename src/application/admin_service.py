"""管理员应用服务（UC-004 添加图书管理员，FR-004）。

依据：specs/09-design-model.md §4.2（AdminService）；specs/03-use-cases.md UC-004；
specs/14-api-spec.md §2.2。权限校验在应用服务层（BR-016 / NFR-003）。
写事务：保存后 commit；异常 rollback 后重抛。
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from src.application.errors import PermissionDeniedError
from src.domain.common.enums import Role
from src.domain.common.errors import ValidationError
from src.domain.model.staff import Librarian
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.librarian_repository import (
    LibrarianRepositoryImpl,
)


class AdminService:
    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock
        self._librarian_repo = LibrarianRepositoryImpl(session, clock)

    def add_librarian(
        self,
        operator_id: int,
        operator_role: Role,
        staff_no: str,
        name: str,
    ) -> Librarian:
        """添加图书管理员（UC-004）。

        1. require_role(SYSTEM_ADMIN)
        2. 校验 staff_no 唯一（缺 → DUPLICATE_KEY → 400）
        3. 创建 Librarian（含分配 id 由 Repository 完成）
        4. 事务：save + commit
        """
        if operator_role != Role.SYSTEM_ADMIN:
            raise PermissionDeniedError("only SYSTEM_ADMIN can add librarians")

        existing = self._librarian_repo.get_by_staff_no(staff_no)
        if existing is not None:
            raise ValidationError(
                f"staff_no {staff_no} already exists",
                details={"reason": "DUPLICATE_KEY"},
            )

        librarian = Librarian(
            id=None,
            staff_no=staff_no,
            name=name,
            role=Role.LIBRARIAN,
            deleted=False,
        )
        try:
            saved = self._librarian_repo.save(librarian)
            self._session.commit()
            return saved
        except Exception:
            self._session.rollback()
            raise
