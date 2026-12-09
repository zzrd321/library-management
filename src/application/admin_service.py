"""管理员应用服务（UC-004 添加馆员 + T19 列表/删除）。

依据：`docs/api/T10-接口契约-v1.md` §5.8；specs/14-api-spec.md §2.2。
权限：全部仅 SYSTEM_ADMIN。
口令：`POST /admins` 必须提供 password，经 bcrypt 哈希后入库（与 T11 登录同一算法）。
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from src.application.errors import PermissionDeniedError
from src.domain.common.enums import Role
from src.domain.common.errors import DuplicateKeyError, EntityNotFoundError, ValidationError
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.admin_query_repository import AdminQueryRepository
from src.infrastructure.security import hash_password


class AdminService:
    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock
        self._query = AdminQueryRepository(session)

    def add_librarian(
        self,
        operator_id: int,
        operator_role: Role,
        staff_no: str,
        name: str,
        password: str,
        role: str = "LIBRARIAN",
    ) -> dict:
        """新增馆员账号（含可登录口令）。"""
        self._require_admin(operator_role)
        if role.upper() == "SYSTEM_ADMIN":
            raise ValidationError(
                "creating SYSTEM_ADMIN via API is not supported; seed it instead"
            )
        if self._query.exists_staff_no(staff_no):
            raise DuplicateKeyError(f"staff_no {staff_no} already exists")

        try:
            row = self._query.create(
                staff_no=staff_no,
                name=name,
                role=Role.LIBRARIAN.value,
                password_hash=hash_password(password),
                created_at=self._clock.now(),
            )
            self._session.commit()
            return row
        except Exception:
            self._session.rollback()
            raise

    def list_admins(
        self,
        operator_role: Role,
        *,
        keyword: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[dict], int]:
        self._require_admin(operator_role)
        return self._query.search(keyword=keyword, page=page, size=size)

    def delete_admin(self, operator_id: int, operator_role: Role, admin_id: int) -> None:
        """逻辑删除馆员账号。

        注：`/admins` 管理的是 librarians 表，操作者是 SYSTEM_ADMIN（system_admins 表），
        两张表主键各自独立，因此不存在「删除自己」的自指冲突；如未来开放系统管理员管理，
        需在此按 (role, id) 组合校验。
        """
        self._require_admin(operator_role)
        try:
            row = self._query.deactivate(admin_id)
            if row is None:
                raise EntityNotFoundError(f"admin {admin_id} not found")
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise

    @staticmethod
    def _require_admin(operator_role: Role) -> None:
        if operator_role is not Role.SYSTEM_ADMIN:
            raise PermissionDeniedError("only SYSTEM_ADMIN can manage admin accounts")
