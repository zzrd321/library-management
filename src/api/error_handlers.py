"""统一异常 → 响应体映射（T10 契约 / T12 MySQL 错误映射）。

依据：specs/14-api-spec.md §1.3（统一错误响应）、团队任务文档「错误码约定」。

映射规则：
- 领域异常：优先取 ``details.reason`` 作为响应 code，否则用异常类型的默认 code；
- 认证异常：``AuthenticationError`` → 401 UNAUTHORIZED（未携带/过期/口令错误）；
- MySQL 数据异常：按 errno 映射（1062 唯一键 → 409 DUPLICATE_KEY；1451/1452 外键 →
  409/400 FK_CONSTRAINT；1213 死锁 / 1205 锁等待 → 503 RETRY_LATER）；
- 请求体/查询参数校验：400 VALIDATION_FAILED（不返回 FastAPI 默认的 422 裸 detail）；
- 路由/框架 HTTPException：按状态码映射为同一响应体形状；
- 其余未捕获异常：500 INTERNAL_ERROR（先记日志，不回显堆栈与 SQL）。

对外只暴露业务可读信息，``details`` 中最多带 mysql_errno 与约束名，不携带 SQL 语句。
"""

from __future__ import annotations

import logging
import re
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.api.schemas.errors import ErrorCode
from src.application.errors import AuthenticationError, PermissionDeniedError
from src.domain.common.errors import (
    BorrowLimitExceeded,
    BusinessRuleViolation,
    ConcurrencyConflictError,
    ConfigurationError,
    EntityNotFoundError,
    ReservationNotAllowed,
    ValidationError,
)

logger = logging.getLogger(__name__)

# reason 值直接作为响应 code 的特殊业务码
_SPECIAL_REASONS = {
    "DUPLICATE_KEY",
    "FK_CONSTRAINT",
    "AMBIGUOUS_IDENTITY",
    "ACTIVE_CARD_EXISTS",
    "CARD_NOT_ACTIVE",
    "OVERDUE_LOAN_EXISTS",
    "ITEM_NOT_AVAILABLE",
    "LOAN_ALREADY_RETURNED",
    "LOAN_NOT_RETURNED",
}

# 异常类型 → 默认 (HTTP 状态码, code)
_DEFAULT_MAP = {
    ValidationError: (400, ErrorCode.VALIDATION_FAILED.value),
    AuthenticationError: (401, ErrorCode.UNAUTHORIZED.value),
    PermissionDeniedError: (403, ErrorCode.PERMISSION_DENIED.value),
    EntityNotFoundError: (404, ErrorCode.NOT_FOUND.value),
    BorrowLimitExceeded: (409, "BORROW_LIMIT_EXCEEDED"),
    ReservationNotAllowed: (409, "RESERVATION_NOT_ALLOWED"),
    BusinessRuleViolation: (409, ErrorCode.BUSINESS_RULE_VIOLATION.value),
    ConcurrencyConflictError: (409, ErrorCode.CONCURRENCY_CONFLICT.value),
    ConfigurationError: (500, ErrorCode.RULE_NOT_CONFIGURED.value),
}

# MySQL errno → (HTTP, code, message)（T12：数据库异常不得冒泡成 500）
_MYSQL_ERROR_MAP = {
    1062: (409, ErrorCode.DUPLICATE_KEY, "duplicate key"),
    1451: (409, ErrorCode.FK_CONSTRAINT, "row is referenced by other rows"),
    1452: (400, ErrorCode.FK_CONSTRAINT, "referenced row does not exist"),
    1213: (503, ErrorCode.RETRY_LATER, "deadlock detected, please retry"),
    1205: (503, ErrorCode.RETRY_LATER, "lock wait timeout, please retry"),
    1048: (400, ErrorCode.VALIDATION_FAILED, "required column is null"),
    1406: (400, ErrorCode.VALIDATION_FAILED, "value too long for column"),
}

# HTTP 状态码 → 响应 code（框架层异常，如 404 路由、405 方法）
_STATUS_CODE_MAP = {
    400: ErrorCode.VALIDATION_FAILED,
    401: ErrorCode.UNAUTHORIZED,
    403: ErrorCode.PERMISSION_DENIED,
    404: ErrorCode.NOT_FOUND,
    405: ErrorCode.METHOD_NOT_ALLOWED,
    409: ErrorCode.BUSINESS_RULE_VIOLATION,
    500: ErrorCode.INTERNAL_ERROR,
    503: ErrorCode.RETRY_LATER,
}

_DUPLICATE_KEY_RE = re.compile(r"for key '([^']+)'")
_FK_NAME_RE = re.compile(r"CONSTRAINT [`']([^`']+)[`']")


def _resolve(exc: Exception) -> tuple[int, str, Optional[dict]]:
    details = getattr(exc, "details", None)
    reason = (details or {}).get("reason") if isinstance(details, dict) else None
    for exc_type, (http, code) in _DEFAULT_MAP.items():
        if isinstance(exc, exc_type):
            if reason in _SPECIAL_REASONS:
                return http, reason, details
            return http, code, details
    return 500, ErrorCode.INTERNAL_ERROR, None


def _make_response(request, exc: Exception) -> JSONResponse:
    # FastAPI/Starlette 异常处理器签名为 (request, exc)
    http, code, details = _resolve(exc)
    message = getattr(exc, "message", None) or str(exc) or code
    body = {"code": code, "message": message, "details": details or {}}
    return JSONResponse(status_code=http, content=body)


def _mysql_cause(exc: BaseException) -> Optional[BaseException]:
    """取 SQLAlchemy 包装的底层 DBAPI 异常（PyMySQL 错误对象带 errno）。"""
    orig = getattr(exc, "orig", None)
    return orig if orig is not None else exc


def _mysql_errno(exc: BaseException) -> Optional[int]:
    """从 DBAPI 异常中提取 MySQL errno；兼容 ``orig.args=(1062, msg)`` 与 ``orig.errno``。"""
    cause = _mysql_cause(exc)
    if cause is None:
        return None
    errno = getattr(cause, "errno", None)
    if isinstance(errno, int):
        return errno
    args = getattr(cause, "args", ())
    if args and isinstance(args[0], int):
        return args[0]
    return None


def _sqlalchemy_response(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    """把 MySQL 数据异常映射为契约错误码（T12），避免 1062/1451/1213 变成 500。"""
    errno = _mysql_errno(exc)
    spec = _MYSQL_ERROR_MAP.get(errno) if errno is not None else None
    if spec is None:
        logger.exception("unmapped database error", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={
                "code": ErrorCode.INTERNAL_ERROR.value,
                "message": "database error",
                "details": {},
            },
        )

    http, code, message = spec
    raw = str(getattr(exc, "orig", exc))
    details: dict = {"mysql_errno": errno}
    if errno == 1062:
        matched = _DUPLICATE_KEY_RE.search(raw)
        if matched:
            details["key"] = matched.group(1)
    elif errno in (1451, 1452):
        matched = _FK_NAME_RE.search(raw)
        if matched:
            details["constraint"] = matched.group(1)

    headers = {"Retry-After": "1"} if http == 503 else None
    return JSONResponse(
        status_code=http,
        content={"code": code.value, "message": message, "details": details},
        headers=headers,
    )


def _handle_request_validation(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """请求体/参数校验失败 → 400 VALIDATION_FAILED（契约要求 400，非 FastAPI 默认 422）。"""
    errors = [
        {
            "loc": ".".join(str(part) for part in err.get("loc", ())),
            "msg": err.get("msg", ""),
            "type": err.get("type", ""),
        }
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=400,
        content={
            "code": ErrorCode.VALIDATION_FAILED.value,
            "message": "request validation failed",
            "details": {"errors": errors},
        },
    )


def _handle_http_exception(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """框架层 HTTPException（404 路由、405 方法等）也统一为 {code,message,details}。"""
    code = _STATUS_CODE_MAP.get(exc.status_code, ErrorCode.INTERNAL_ERROR)
    detail = exc.detail if isinstance(exc.detail, str) else "http error"
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": code.value, "message": detail, "details": {}},
        headers=getattr(exc, "headers", None),
    )


def _handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unexpected error")
    return JSONResponse(
        status_code=500,
        content={
            "code": ErrorCode.INTERNAL_ERROR.value,
            "message": "internal server error",
            "details": {},
        },
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ValidationError, _make_response)
    app.add_exception_handler(AuthenticationError, _make_response)
    app.add_exception_handler(PermissionDeniedError, _make_response)
    app.add_exception_handler(EntityNotFoundError, _make_response)
    app.add_exception_handler(BusinessRuleViolation, _make_response)
    app.add_exception_handler(ReservationNotAllowed, _make_response)
    app.add_exception_handler(ConcurrencyConflictError, _make_response)
    app.add_exception_handler(ConfigurationError, _make_response)
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    app.add_exception_handler(RequestValidationError, _handle_request_validation)
    app.add_exception_handler(SQLAlchemyError, _sqlalchemy_response)
    app.add_exception_handler(Exception, _handle_unexpected)
