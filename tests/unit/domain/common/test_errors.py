"""领域异常层级与 details 传递单元测试。"""

from __future__ import annotations

from src.domain.common.errors import (
    BorrowLimitExceeded,
    BusinessRuleViolation,
    CardNotActiveError,
    ConcurrencyConflictError,
    ConfigurationError,
    DomainError,
    EntityNotFoundError,
    InflightBusinessExists,
    ItemNotAvailable,
    OverdueLoanExists,
    ReservationNotAllowed,
    ValidationError,
)


def test_inheritance_hierarchy() -> None:
    assert issubclass(BusinessRuleViolation, DomainError)
    assert issubclass(CardNotActiveError, BusinessRuleViolation)
    assert issubclass(BorrowLimitExceeded, BusinessRuleViolation)
    assert issubclass(OverdueLoanExists, BusinessRuleViolation)
    assert issubclass(ItemNotAvailable, BusinessRuleViolation)
    assert issubclass(ReservationNotAllowed, BusinessRuleViolation)
    assert issubclass(InflightBusinessExists, BusinessRuleViolation)
    assert issubclass(EntityNotFoundError, DomainError)
    assert issubclass(ValidationError, DomainError)
    assert issubclass(ConcurrencyConflictError, DomainError)
    assert issubclass(ConfigurationError, DomainError)


def test_business_rule_violation_carries_details() -> None:
    err = BorrowLimitExceeded(current=5, limit=5)
    assert err.details == {"current": 5, "limit": 5}
    assert isinstance(err, BusinessRuleViolation)


def test_reservation_not_allowed_reason() -> None:
    err = ReservationNotAllowed(reason="AVAILABLE_EXISTS")
    assert err.details == {"reason": "AVAILABLE_EXISTS"}
    assert isinstance(err, BusinessRuleViolation)


def test_base_details_passthrough() -> None:
    err = DomainError(message="boom", details={"field": "x"})
    assert err.message == "boom"
    assert err.details == {"field": "x"}
