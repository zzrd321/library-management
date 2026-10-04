"""身份解析与依赖注入（FastAPI Depends）。

依据：specs/14-api-spec.md §1.2（鉴权头）；specs/07-architecture.md §2.4（Clock 注入）。
- get_session：从全局唯一 Engine 创建 Session（yield + finally 关闭）；
- get_clock：生产环境返回 SystemClock；
- get_operator：解析 X-User-Id / X-Librarian-Id / X-Admin-Id → (operator_id, operator_role)；
- require_role：Controller 层快速失败守卫（应用服务层仍须独立校验，见下）。
"""

from __future__ import annotations

from functools import lru_cache
from typing import Optional

from fastapi import Depends, Header
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from src.application.errors import PermissionDeniedError
from src.domain.common.enums import Role
from src.domain.common.errors import ValidationError
from src.infrastructure.clock import Clock, SystemClock
from src.infrastructure.db import DEFAULT_DATABASE_URL, create_engine_and_session


@lru_cache(maxsize=1)
def _get_engine() -> Engine:
    """全局唯一 Engine（SQLAlchemy 官方推荐：长生命周期单例，避免每次请求重建）。

    复用 db.create_engine_and_session 的引擎配置（WAL + 外键 PRAGMA）。
    """
    engine, _ = create_engine_and_session(DEFAULT_DATABASE_URL)
    return engine


def get_session():
    engine = _get_engine()
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()


def get_clock() -> Clock:
    return SystemClock()


def get_operator(
    x_user_id: Optional[int] = Header(None, alias="X-User-Id"),
    x_librarian_id: Optional[int] = Header(None, alias="X-Librarian-Id"),
    x_admin_id: Optional[int] = Header(None, alias="X-Admin-Id"),
) -> tuple[int, Role]:
    provided = [
        (x_user_id, Role.READER),
        (x_librarian_id, Role.LIBRARIAN),
        (x_admin_id, Role.SYSTEM_ADMIN),
    ]
    present = [(uid, role) for uid, role in provided if uid is not None]

    # 三者至多携带其一；否则 400 AMBIGUOUS_IDENTITY
    if len(present) > 1:
        raise ValidationError(
            "multiple identity headers provided",
            details={"reason": "AMBIGUOUS_IDENTITY"},
        )
    # 三者皆无 → 未携带身份
    if not present:
        raise PermissionDeniedError("no identity provided")

    operator_id, operator_role = present[0]
    return (operator_id, operator_role)


def require_role(*allowed_roles: Role):
    """Controller 层快速失败守卫。

    本函数用于 Controller 层快速失败；应用服务层必须独立再做角色校验（NFR-003）。
    两处允许重复，不得只依赖一处。
    """

    def _check(
        operator: tuple[int, Role] = Depends(get_operator),
    ) -> tuple[int, Role]:
        _, role = operator
        if role not in allowed_roles:
            raise PermissionDeniedError("operator role not allowed")
        return operator

    return _check
