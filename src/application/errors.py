"""应用服务层异常（独立于领域层）。

依据：specs/07-architecture.md §5.1（PermissionDeniedError 平行于 DomainError 层级，
是"应用服务层抛出，越权访问"的独立异常）。
本模块不继承领域 ``DomainError``，避免 API 层捕获时与领域异常混淆；
携带 ``message`` 与 ``details`` 供 error_handlers 组装统一响应体（{code, message, details}）。
"""

from __future__ import annotations


class PermissionDeniedError(Exception):
    """越权访问（映射 HTTP 403，code=PERMISSION_DENIED）。

    由应用服务层（角色校验失败，NFR-003）或 API 层（身份解析缺失）抛出。
    """

    def __init__(
        self, message: str = "permission denied", details: dict | None = None
    ) -> None:
        super().__init__(message)
        self.message = message
        self.details: dict | None = details or {"reason": "PERMISSION_DENIED"}


class AuthenticationError(Exception):
    """未认证（映射 HTTP 401，code=UNAUTHORIZED）。

    T11 引入：账号/口令错误、未携带 token、token 过期或签名不合法。
    与 ``PermissionDeniedError``（已认证但无权限）区分，前端据此决定「跳登录」还是「跳 403」。
    """

    def __init__(self, message: str = "unauthorized", details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: dict | None = details or {"reason": "UNAUTHORIZED"}
