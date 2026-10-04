"""统一异常 → 响应体映射（specs/14-api-spec.md §1.3）。

约定：领域异常携带 details.reason 作为业务错误码载体。error_handlers 优先取
details.reason 作为响应 code；无 reason 时回退到异常默认 code。

映射表：
- ValidationError          → 400 VALIDATION_FAILED（reason∈{DUPLICATE_KEY,AMBIGUOUS_IDENTITY} 则用 reason）
- PermissionDeniedError    → 403 PERMISSION_DENIED
- EntityNotFoundError      → 404 NOT_FOUND
- BusinessRuleViolation    → 409 BUSINESS_RULE_VIOLATION（reason=ACTIVE_CARD_EXISTS 则用 reason）
- ConcurrencyConflictError → 409 CONCURRENCY_CONFLICT
- ConfigurationError       → 500 RULE_NOT_CONFIGURED
- 未捕获 Exception         → 500 INTERNAL_ERROR（先 log 再返回，不暴露堆栈）
"""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.application.errors import PermissionDeniedError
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
    ValidationError: (400, "VALIDATION_FAILED"),
    PermissionDeniedError: (403, "PERMISSION_DENIED"),
    EntityNotFoundError: (404, "NOT_FOUND"),
    BorrowLimitExceeded: (409, "BORROW_LIMIT_EXCEEDED"),
    ReservationNotAllowed: (409, "RESERVATION_NOT_ALLOWED"),
    BusinessRuleViolation: (409, "BUSINESS_RULE_VIOLATION"),
    ConcurrencyConflictError: (409, "CONCURRENCY_CONFLICT"),
    ConfigurationError: (500, "RULE_NOT_CONFIGURED"),
}


def _resolve(exc: Exception) -> tuple[int, str, Optional[dict]]:
    details = getattr(exc, "details", None)
    reason = (details or {}).get("reason") if isinstance(details, dict) else None
    for exc_type, (http, code) in _DEFAULT_MAP.items():
        if isinstance(exc, exc_type):
            if reason in _SPECIAL_REASONS:
                return http, reason, details
            return http, code, details
    return 500, "INTERNAL_ERROR", None


def _make_response(request, exc: Exception) -> JSONResponse:
    # FastAPI/Starlette 异常处理器签名为 (request, exc)
    http, code, details = _resolve(exc)
    message = getattr(exc, "message", None) or str(exc) or code
    body = {"code": code, "message": message, "details": details or {}}
    return JSONResponse(status_code=http, content=body)


def _handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unexpected error")
    return JSONResponse(
        status_code=500,
        content={
            "code": "INTERNAL_ERROR",
            "message": "internal server error",
            "details": {},
        },
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ValidationError, _make_response)
    app.add_exception_handler(PermissionDeniedError, _make_response)
    app.add_exception_handler(EntityNotFoundError, _make_response)
    app.add_exception_handler(BusinessRuleViolation, _make_response)
    app.add_exception_handler(ReservationNotAllowed, _make_response)
    app.add_exception_handler(ConcurrencyConflictError, _make_response)
    app.add_exception_handler(ConfigurationError, _make_response)
    app.add_exception_handler(Exception, _handle_unexpected)
