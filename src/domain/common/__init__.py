"""领域公共构件：值对象（Money/Barcode/ISBN/ReaderNumber/BorrowPeriod）、枚举、领域异常。

依据：specs/05-domain-model.md §4。本包为领域层一部分，禁止 import Web/ORM 框架。
"""

from src.domain.common.barcode import Barcode
from src.domain.common.borrow_period import BorrowPeriod
from src.domain.common.enums import (
    CardStatus,
    FineStatus,
    ItemStatus,
    ItemType,
    Language,
    LoanStatus,
    ReaderCategory,
    ReservationStatus,
    Role,
)
from src.domain.common.errors import (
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
    BorrowLimitExceeded,
)
from src.domain.common.isbn import ISBN
from src.domain.common.money import Money
from src.domain.common.reader_number import ReaderNumber

__all__ = [
    "ReaderCategory",
    "CardStatus",
    "ItemStatus",
    "ItemType",
    "Language",
    "LoanStatus",
    "ReservationStatus",
    "FineStatus",
    "Role",
    "Money",
    "Barcode",
    "ISBN",
    "ReaderNumber",
    "BorrowPeriod",
    "DomainError",
    "BusinessRuleViolation",
    "BorrowLimitExceeded",
    "CardNotActiveError",
    "OverdueLoanExists",
    "ItemNotAvailable",
    "ReservationNotAllowed",
    "InflightBusinessExists",
    "EntityNotFoundError",
    "ValidationError",
    "ConcurrencyConflictError",
    "ConfigurationError",
]
