"""ORM ↔ 领域实体 Mapper 双向转换测试（不落库，直接构造 ORM 对象）。

覆盖：STI 判别列重建子类、id 透传（D-sti 修正2）、Money↔cents、
ReaderNumber/Barcode 转换、枚举字符串↔Python Enum、BookTitle 不 eager 集合。
"""

from __future__ import annotations

from src.domain.common.enums import Language, LoanStatus, Role
from src.domain.common.isbn import ISBN
from src.domain.common.money import Money
from src.domain.common.reader_number import ReaderNumber
from src.domain.factory import ReaderFactory, LibraryItemFactory
from src.domain.model import Book, StudentReader, TeacherReader, Thesis, Librarian, SystemAdmin
from src.infrastructure.mappers import (
    book_title_to_domain,
    book_title_to_orm,
    borrow_card_to_domain,
    borrow_card_to_orm,
    fine_record_to_domain,
    fine_record_to_orm,
    library_item_to_domain,
    library_item_to_orm,
    loan_to_domain,
    loan_to_orm,
    reader_to_domain,
    reader_to_orm,
    reservation_to_domain,
    reservation_to_orm,
    to_domain_librarian,
    to_domain_system_admin,
    to_orm_librarian,
    to_orm_system_admin,
)
from src.infrastructure.orm_models.borrow_card import BorrowCardORM
from src.infrastructure.orm_models.book_title import BookTitleORM
from src.infrastructure.orm_models.fine_record import FineRecordORM
from src.infrastructure.orm_models.librarian import LibrarianORM
from src.infrastructure.orm_models.library_item import LibraryItemORM
from src.infrastructure.orm_models.loan import LoanORM
from src.infrastructure.orm_models.reader import ReaderORM
from src.infrastructure.orm_models.reservation import ReservationORM
from src.infrastructure.orm_models.system_admin import SystemAdminORM


def test_reader_sti_teacher_roundtrip():
    orm = ReaderORM(
        id=1, reader_no="T001", name="Prof", reader_category="TEACHER",
        contact="x@y.z", department="CS", registered_at="2026-01-01",
    )
    r = reader_to_domain(orm)
    assert isinstance(r, TeacherReader)
    assert r.id == 1  # D-sti 修正2：id 透传
    assert r.reader_number == ReaderNumber("T001")
    assert r.department == "CS"
    back = reader_to_orm(r)
    assert back.reader_category == "TEACHER"
    assert back.department == "CS"
    assert back.grade is None


def test_reader_sti_student_roundtrip():
    orm = ReaderORM(
        id=2, reader_no="S001", name="Stu", reader_category="UNDERGRADUATE",
        grade="2026", registered_at="2026-01-01",
    )
    r = reader_to_domain(orm)
    assert isinstance(r, StudentReader)
    assert r.grade == "2026"
    back = reader_to_orm(r)
    assert back.grade == "2026"
    assert back.department is None


def test_library_item_book_roundtrip():
    orm = LibraryItemORM(
        id=1, barcode="B1", title_id=10, item_type="CHINESE_BOOK",
        status="AVAILABLE", location="A1", edition="3rd",
    )
    it = library_item_to_domain(orm)
    assert isinstance(it, Book)
    assert it.id == 1
    assert it.language == Language.CHINESE
    assert it.edition == "3rd"
    back = library_item_to_orm(it)
    assert back.item_type == "CHINESE_BOOK"
    assert back.language == "CHINESE"
    assert back.edition == "3rd"
    assert back.issue_no is None
    assert back.advisor is None


def test_library_item_thesis_roundtrip():
    orm = LibraryItemORM(
        id=2, barcode="T1", title_id=20, item_type="THESIS",
        status="AVAILABLE", advisor="Prof", awarding_unit="Uni", degree="PhD",
    )
    it = library_item_to_domain(orm)
    assert isinstance(it, Thesis)
    assert it.advisor == "Prof"
    assert it.awarding_unit == "Uni"
    assert it.degree == "PhD"
    back = library_item_to_orm(it)
    assert back.advisor == "Prof"
    assert back.language is None
    assert back.edition is None


def test_fine_record_money_roundtrip():
    orm = FineRecordORM(
        id=1, loan_id=5, reader_id=9, item_type="CHINESE_BOOK",
        overdue_days=3, daily_rate_cents=20, amount_cents=60, status="UNPAID",
    )
    fr = fine_record_to_domain(orm)
    assert fr.daily_rate == Money(20)
    assert fr.amount == Money(60)
    back = fine_record_to_orm(fr)
    assert back.daily_rate_cents == 20
    assert back.amount_cents == 60


def test_loan_enum_roundtrip():
    orm = LoanORM(
        id=1, reader_id=1, item_id=1, borrowed_at="2026-01-01", due_date="2026-01-10",
        operator_id=2, operator_role="LIBRARIAN", status="ACTIVE",
        created_at="2026-01-01T00:00:00",
    )
    loan = loan_to_domain(orm)
    assert loan.status == LoanStatus.ACTIVE
    assert loan.operator_role == Role.LIBRARIAN
    back = loan_to_orm(loan)
    assert back.status == "ACTIVE"
    assert back.operator_role == "LIBRARIAN"


def test_book_title_no_eager_collections():
    orm = BookTitleORM(
        id=1, title="T", authors="A", isbn="9787111111111", publisher="P",
        category_code="TP", item_type="CHINESE_BOOK", created_at="2026-01-01T00:00:00",
    )
    bt = book_title_to_domain(orm)
    assert bt.title == "T"
    assert bt.isbn == ISBN("9787111111111")
    assert bt.items == []          # D-修正3：不 eager-load
    assert bt.reservations == []
    back = book_title_to_orm(bt)
    assert back.item_type == "CHINESE_BOOK"


def test_staff_roundtrip():
    l = LibrarianORM(id=1, staff_no="L1", name="Lib", role="LIBRARIAN")
    dom = to_domain_librarian(l)
    assert isinstance(dom, Librarian)
    assert dom.role == Role.LIBRARIAN
    assert to_orm_librarian(dom).role == "LIBRARIAN"

    sa = SystemAdminORM(id=2, staff_no="A1", name="Admin", role="SYSTEM_ADMIN")
    dom2 = to_domain_system_admin(sa)
    assert isinstance(dom2, SystemAdmin)
    assert dom2.role == Role.SYSTEM_ADMIN


def test_reservation_datetime_roundtrip():
    orm = ReservationORM(
        id=1, reader_id=1, title_id=1, created_at="2026-01-01T09:30:00",
        status="READY", ready_at="2026-01-02T08:00:00", expire_at="2026-01-05T08:00:00",
    )
    r = reservation_to_domain(orm)
    assert r.status.value == "READY"
    assert r.ready_at is not None
    back = reservation_to_orm(r)
    assert back.ready_at == "2026-01-02T08:00:00"


def test_borrow_card_roundtrip():
    orm = BorrowCardORM(
        id=1, card_no="C1", reader_id=1, status="ACTIVE",
        issued_at="2026-01-01", updated_at="2026-02-01",
    )
    c = borrow_card_to_domain(orm)
    assert c.card_no == "C1"
    assert c.status.value == "ACTIVE"
    back = borrow_card_to_orm(c)
    assert back.status == "ACTIVE"
    assert back.issued_at == "2026-01-01"
