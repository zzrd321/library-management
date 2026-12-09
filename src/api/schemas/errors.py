"""统一错误响应体与错误码常量（T10 契约 / T12 MySQL 错误映射）。

依据：团队任务文档「错误码约定」；specs/14-api-spec.md §1.3。

约定（冻结）：
- 错误响应体固定为 ``{code, message, details}``，由 ``src/api/error_handlers.py`` 统一产出；
- ``code`` 取本模块 ``ErrorCode`` 的取值；业务细分原因放 ``details.reason``；
- 数据库异常映射为 ``DUPLICATE_KEY`` / ``FK_CONSTRAINT`` / ``RETRY_LATER``，不向外暴露 SQL 语句。
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ErrorCode(str, Enum):
    """错误码枚举（字符串值即对外 code，禁止在 Controller 内手写裸字符串）。"""

    # 400
    VALIDATION_FAILED = "VALIDATION_FAILED"
    # 401 / 403
    UNAUTHORIZED = "UNAUTHORIZED"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    # 404 / 405
    NOT_FOUND = "NOT_FOUND"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    # 409
    DUPLICATE_KEY = "DUPLICATE_KEY"
    FK_CONSTRAINT = "FK_CONSTRAINT"
    BUSINESS_RULE_VIOLATION = "BUSINESS_RULE_VIOLATION"
    CONCURRENCY_CONFLICT = "CONCURRENCY_CONFLICT"
    # 500 / 503
    RULE_NOT_CONFIGURED = "RULE_NOT_CONFIGURED"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    RETRY_LATER = "RETRY_LATER"


class ErrorBody(BaseModel):
    """统一错误响应体（用于 OpenAPI 文档与契约校验）。"""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "code": "DUPLICATE_KEY",
                "message": "duplicate key",
                "details": {"mysql_errno": 1062},
            }
        }
    )

    code: str = Field(..., description="错误码，见团队契约错误码表")
    message: str = Field(..., description="人类可读的错误说明")
    details: dict[str, Any] = Field(
        default_factory=dict, description="附加上下文（如 details.reason、current/limit）"
    )


# 供 router 声明 responses= 使用，保证 OpenAPI 中错误响应体与实现一致。
ERROR_RESPONSES: dict[int, dict[str, Any]] = {
    400: {"model": ErrorBody, "description": "请求校验失败（VALIDATION_FAILED / FK_CONSTRAINT）"},
    401: {"model": ErrorBody, "description": "未认证（UNAUTHORIZED）"},
    403: {"model": ErrorBody, "description": "无权限（PERMISSION_DENIED）"},
    404: {"model": ErrorBody, "description": "目标不存在（NOT_FOUND）"},
    409: {
        "model": ErrorBody,
        "description": "冲突（DUPLICATE_KEY / FK_CONSTRAINT / BUSINESS_RULE_VIOLATION）",
    },
    503: {"model": ErrorBody, "description": "数据库忙，可重试（RETRY_LATER）"},
}
