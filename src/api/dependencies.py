"""身份解析与依赖注入（FastAPI Depends）。

依据：`docs/api/T10-接口契约-v1.md` §2（Bearer JWT）；specs/07-architecture.md §2.4（Clock 注入）。

- get_session：从全局唯一 Engine 创建 Session（yield + finally 关闭）；
- get_clock：生产环境返回 SystemClock；
- get_current_claims：解析 ``Authorization: Bearer <JWT>`` → (id, role) 声明，失败 401；
- get_operator：优先 Bearer token；测试环境可回退到 X-User-Id / X-Librarian-Id / X-Admin-Id；
- require_role：Controller 层快速失败守卫（应用服务层仍须独立校验）。
"""

from __future__ import annotations

from functools import lru_cache
from typing import Optional

from fastapi import Depends, Header
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from src.application.errors import AuthenticationError, PermissionDeniedError
from src.config import AUTH_ALLOW_LEGACY_HEADERS
from src.domain.common.enums import Role
from src.domain.common.errors import ValidationError
from src.infrastructure.clock import Clock, SystemClock
from src.infrastructure.db import create_engine_and_session
from src.infrastructure.security import (
    TokenClaims,
    TokenInvalidError,
    decode_access_token,
)


@lru_cache(maxsize=1)
def _get_engine() -> Engine:
    """全局唯一 Engine（SQLAlchemy 官方推荐：长生命周期单例，避免每次请求重建）。

    连接参数见 ``src/config.py``（MySQL + pool_pre_ping，T06）。
    """
    engine, _ = create_engine_and_session()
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


def get_current_claims(
    authorization: Optional[str] = Header(None, alias="Authorization"),
) -> TokenClaims:
    """解析 Bearer token；缺失/格式错误/过期/签名不符一律 401 UNAUTHORIZED。"""
    if not authorization:
        raise AuthenticationError("missing bearer token")

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise AuthenticationError("invalid authorization header")

    try:
        return decode_access_token(token.strip())
    except TokenInvalidError as exc:
        raise AuthenticationError(str(exc)) from exc


def get_operator(
    authorization: Optional[str] = Header(None, alias="Authorization"),
    x_user_id: Optional[int] = Header(None, alias="X-User-Id"),
    x_librarian_id: Optional[int] = Header(None, alias="X-Librarian-Id"),
    x_admin_id: Optional[int] = Header(None, alias="X-Admin-Id"),
) -> tuple[int, Role]:
    """解析操作人身份。

    生产路径：``Authorization: Bearer <JWT>``。
    测试路径：仅当 ``AUTH_ALLOW_LEGACY_HEADERS=1`` 时兼容三类身份头（团队文档「生产禁用」），
    三者至多携带其一；都不带 → 401（未认证），带了多个 → 400 AMBIGUOUS_IDENTITY。
    """
    if authorization:
        claims = get_current_claims(authorization)
        return (claims.account_id, claims.role)

    if not AUTH_ALLOW_LEGACY_HEADERS:
        raise AuthenticationError("missing bearer token")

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
    # 三者皆无 → 未认证（401，契约：401 未认证 / 403 越权）
    if not present:
        raise AuthenticationError("missing credentials")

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
