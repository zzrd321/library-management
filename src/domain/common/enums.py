"""领域枚举（值对象）。

依据：specs/05-domain-model.md §4；specs/14-api-spec.md §1.4（取值严格一致）。
所有枚举以 ``str, Enum`` 定义，成员 ``value == name``，便于后续 Pydantic DTO 直接复用与序列化。
本模块属于领域层，仅依赖标准库 enum，禁止 import Web/ORM 框架。
"""

from __future__ import annotations

from enum import Enum


class ReaderCategory(str, Enum):
    JUNIOR_COLLEGE = "JUNIOR_COLLEGE"
    UNDERGRADUATE = "UNDERGRADUATE"
    POSTGRADUATE = "POSTGRADUATE"
    DOCTORAL = "DOCTORAL"
    TEACHER = "TEACHER"


class CardStatus(str, Enum):
    ACTIVE = "ACTIVE"
    LOST = "LOST"
    FROZEN = "FROZEN"
    CANCELLED = "CANCELLED"


class ItemStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    BORROWED = "BORROWED"
    RESERVED = "RESERVED"
    UNAVAILABLE = "UNAVAILABLE"


class ItemType(str, Enum):
    CHINESE_BOOK = "CHINESE_BOOK"
    FOREIGN_BOOK = "FOREIGN_BOOK"
    CHINESE_MAGAZINE = "CHINESE_MAGAZINE"
    FOREIGN_MAGAZINE = "FOREIGN_MAGAZINE"
    THESIS = "THESIS"


class Language(str, Enum):
    CHINESE = "CHINESE"
    FOREIGN = "FOREIGN"


class LoanStatus(str, Enum):
    ACTIVE = "ACTIVE"
    RETURNED = "RETURNED"


class ReservationStatus(str, Enum):
    WAITING = "WAITING"
    READY = "READY"
    CANCELLED = "CANCELLED"
    FULFILLED = "FULFILLED"


class FineStatus(str, Enum):
    UNPAID = "UNPAID"
    PAID = "PAID"


class Role(str, Enum):
    READER = "READER"
    LIBRARIAN = "LIBRARIAN"
    SYSTEM_ADMIN = "SYSTEM_ADMIN"
