"""领域异常层级（仅抛出，不捕获、不转 HTTP）。

依据：specs/07-architecture.md §5.1（异常层级）。
异常由 api/error_handlers.py 在 T-06 捕获并映射为统一响应体（见 specs/14-api-spec.md §1.3）：
直接读取 ``exc.details`` 组装 {code, message, details}。
领域层不依赖任何 Web/ORM 框架。
"""

from __future__ import annotations


class DomainError(Exception):
    """领域异常基类。"""

    def __init__(self, message: str = "", details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: dict | None = details


class BusinessRuleViolation(DomainError):
    """业务规则冲突（映射 HTTP 409，code=BUSINESS_RULE_VIOLATION）。

    ``details`` 由 T-06 的 error_handlers 直接读取并写入响应体。
    """

    def __init__(self, message: str = "", details: dict | None = None) -> None:
        super().__init__(message=message, details=details)


class CardNotActiveError(BusinessRuleViolation):
    def __init__(self, message: str = "borrow card is not active") -> None:
        super().__init__(message=message, details={"reason": "CARD_NOT_ACTIVE"})


class BorrowLimitExceeded(BusinessRuleViolation):
    def __init__(self, current: int, limit: int) -> None:
        super().__init__(
            message=f"borrow limit exceeded: {current}/{limit}",
            details={"current": current, "limit": limit},
        )


class OverdueLoanExists(BusinessRuleViolation):
    def __init__(self, message: str = "reader has overdue loan") -> None:
        super().__init__(message=message, details={"reason": "OVERDUE_LOAN_EXISTS"})


class ItemNotAvailable(BusinessRuleViolation):
    def __init__(self, message: str = "item is not available") -> None:
        super().__init__(message=message, details={"reason": "ITEM_NOT_AVAILABLE"})


class ReservationNotAllowed(BusinessRuleViolation):
    def __init__(self, reason: str, message: str | None = None) -> None:
        # reason: AVAILABLE_EXISTS / LIMIT_REACHED / DUPLICATE
        super().__init__(
            message=message or f"reservation not allowed: {reason}",
            details={"reason": reason},
        )


class InflightBusinessExists(BusinessRuleViolation):
    def __init__(self, message: str = "inflight business exists") -> None:
        super().__init__(message=message, details={"reason": "INFLIGHT_BUSINESS"})


class DuplicateKeyError(BusinessRuleViolation):
    """业务唯一键冲突（映射 409 DUPLICATE_KEY）。

    用于「先查后写」的业务级唯一性校验（学号/工号/条码/证号）；
    数据库 1062 由 ``error_handlers`` 直接映射为同一错误码。
    """

    def __init__(self, message: str = "duplicate key") -> None:
        super().__init__(message=message, details={"reason": "DUPLICATE_KEY"})


class EntityNotFoundError(DomainError):
    def __init__(self, message: str = "entity not found") -> None:
        super().__init__(message=message, details={"reason": "NOT_FOUND"})


class ValidationError(DomainError):
    """领域层校验失败（如唯一键冲突、值对象非法）。

    注意：本 ValidationError 与 pydantic.ValidationError 无关。
    前者是领域层业务/值对象校验失败（映射 HTTP 400 VALIDATION_FAILED 或 409 DUPLICATE_KEY），
    后者是 Pydantic DTO 语法/格式校验失败；应用服务层（T-06+）应显式区分。
    """

    def __init__(self, message: str = "validation failed", details: dict | None = None) -> None:
        super().__init__(message=message, details=details)


class ConcurrencyConflictError(DomainError):
    def __init__(self, message: str = "concurrency conflict") -> None:
        super().__init__(message=message, details={"reason": "CONCURRENCY_CONFLICT"})


class ConfigurationError(DomainError):
    def __init__(self, message: str = "required rule not configured") -> None:
        super().__init__(message=message, details={"reason": "RULE_NOT_CONFIGURED"})
