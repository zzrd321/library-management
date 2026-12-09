"""读者实体（抽象基类）与学生 / 教师子类。

依据：specs/05-domain-model.md §3.1~§3.3、§2（建模原则）；specs/02-requirements.md BR-002、BR-014、BR-016。
本模块属于领域层，仅依赖 src.domain.common 与标准库，禁止 import Web/ORM 框架。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Optional

from src.domain.common.enums import (
    CardStatus,
    LoanStatus,
    ReaderCategory,
    ReservationStatus,
)
from src.domain.common.errors import ValidationError
from src.domain.common.reader_number import ReaderNumber
from src.domain.model.borrow_card import BorrowCard


class Reader(ABC):
    """读者（抽象基类）。持有读者分类与（可选）有效借阅证（聚合内 1:0..1，BR-001）。"""

    def __init__(
        self,
        id: Optional[int],
        name: str,
        category: ReaderCategory,
        reader_number,
        contact: str,
        registered_at: date,
        borrow_card: Optional[BorrowCard] = None,
        deleted: bool = False,
    ) -> None:
        self._id = id
        self._name = name
        self._category = category
        self._reader_number = (
            reader_number if isinstance(reader_number, ReaderNumber) else ReaderNumber(reader_number)
        )
        self._contact = contact
        self._registered_at = registered_at
        self._borrow_card = borrow_card
        self._deleted = deleted

    # ---- 标识与属性 ----
    @property
    def id(self) -> Optional[int]:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def category(self) -> ReaderCategory:
        return self._category

    @property
    def reader_number(self) -> ReaderNumber:
        return self._reader_number

    @property
    def contact(self) -> str:
        return self._contact

    @property
    def registered_at(self) -> date:
        return self._registered_at

    @property
    def borrow_card(self) -> Optional[BorrowCard]:
        return self._borrow_card

    @property
    def deleted(self) -> bool:
        return self._deleted

    # ---- 行为 ----
    def is_active(self) -> bool:
        return not self._deleted

    def update_profile(self, *, name: Optional[str] = None, contact: Optional[str] = None) -> None:
        """修改姓名/联系方式（T13 编辑读者）。

        ``reader_no`` 为业务唯一键，不可修改；``name`` 显式传入空串视为非法。
        """
        if name is not None:
            cleaned = name.strip()
            if not cleaned:
                raise ValidationError("reader name must not be empty")
            self._name = cleaned
        if contact is not None:
            self._contact = contact.strip()

    def deactivate(self) -> None:
        """逻辑删除（T13 删除读者）；是否允许删除由应用服务层按在借/欠费判定。"""
        self._deleted = True

    def has_valid_card(self) -> bool:
        return self._borrow_card is not None and self._borrow_card.status == CardStatus.ACTIVE

    def current_loan_count(self, loans) -> int:
        return sum(
            1
            for l in loans
            if getattr(l, "reader_id", None) == self._id and l.status == LoanStatus.ACTIVE
        )

    def has_overdue(self, loans, today: date) -> bool:
        return any(
            getattr(l, "reader_id", None) == self._id
            and l.status == LoanStatus.ACTIVE
            and l.due_date < today
            for l in loans
        )

    def can_reserve(self, reservations, max_reservations: int) -> bool:
        """是否可发起预约。

        语义：持有有效借阅证且本人有效预约（WAITING/READY）数 < max_reservations。
        max_reservations 由调用方（T-10 ReservationService）传入（默认 3，BR-011）。
        重复预约校验由 ReservationQueue.enqueue 负责（T-10）。
        """
        if self._deleted or not self.has_valid_card():
            return False
        active = [
            r
            for r in reservations
            if getattr(r, "reader_id", None) == self._id
            and r.status in (ReservationStatus.WAITING, ReservationStatus.READY)
        ]
        return len(active) < max_reservations

    @abstractmethod
    def allowed_categories(self) -> set[ReaderCategory]:
        ...


class StudentReader(Reader):
    def __init__(self, *args, grade: Optional[str] = None, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        if self._category not in self.allowed_categories():
            raise ValidationError("StudentReader category must be a student category")
        self._grade = grade

    @property
    def grade(self) -> Optional[str]:
        return self._grade

    def update_grade(self, grade: Optional[str]) -> None:
        """修改年级（T13；非学生类读者不适用）。"""
        self._grade = grade

    def allowed_categories(self) -> set[ReaderCategory]:
        return {
            ReaderCategory.JUNIOR_COLLEGE,
            ReaderCategory.UNDERGRADUATE,
            ReaderCategory.POSTGRADUATE,
            ReaderCategory.DOCTORAL,
        }


class TeacherReader(Reader):
    def __init__(self, *args, department: Optional[str] = None, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        if self._category != ReaderCategory.TEACHER:
            raise ValidationError("TeacherReader category must be TEACHER")
        self._department = department

    @property
    def department(self) -> Optional[str]:
        return self._department

    def update_department(self, department: Optional[str]) -> None:
        """修改院系（T13；仅教师类读者）。"""
        self._department = department

    def allowed_categories(self) -> set[ReaderCategory]:
        return {ReaderCategory.TEACHER}
