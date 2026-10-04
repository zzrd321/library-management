"""Clock 注入集成测试。

依据：T-03b 计划 A 约束、H.8。用 FixedClock(date(2026, 10, 1)) 构造 Repository，
save 后断言数据库 created_at 等于注入值（而非系统日期），证明时钟经 Clock 接口注入 ORM 层：
- fine_records.created_at 为 String(10) 日期 → "2026-10-01"（clock.today()）；
- loans.created_at / book_titles.created_at 为 String(19) datetime → "2026-10-01T00:00:00"（clock.now()）。
直接查 ORM 对象以核验落库值。
"""

from __future__ import annotations

from datetime import date, datetime

from src.domain.common.barcode import Barcode
from src.domain.common.enums import ItemType
from src.domain.common.isbn import ISBN
from src.domain.common.money import Money
from src.domain.factory import LibraryItemFactory
from src.domain.model import BookTitle, FineRecord, Loan
from src.domain.common.enums import FineStatus, Role
from src.infrastructure.clock import FixedClock
from src.infrastructure.orm_models.book_title import BookTitleORM
from src.infrastructure.orm_models.fine_record import FineRecordORM
from src.infrastructure.orm_models.loan import LoanORM
from src.infrastructure.repositories import (
    BookTitleRepositoryImpl,
    FineRecordRepositoryImpl,
    LoanRepositoryImpl,
)


def test_fine_record_created_at_from_fixed_clock(session):
    repo = FineRecordRepositoryImpl(session, FixedClock(date(2026, 10, 1)))
    saved = repo.save(
        FineRecord(
            id=None,
            loan_id=1,
            reader_id=1,
            item_type=ItemType.CHINESE_BOOK,
            overdue_days=1,
            daily_rate=Money(100),
            amount=Money(100),
            status=FineStatus.UNPAID,
            created_at=None,  # 触发 Repository 注入 clock.today()
        )
    )
    orm = session.query(FineRecordORM).filter_by(id=saved.id).first()
    assert orm.created_at == "2026-10-01"


def test_loan_created_at_from_fixed_clock(session):
    repo = LoanRepositoryImpl(session, FixedClock(date(2026, 10, 1)))
    saved = repo.save(
        Loan(
            id=None,
            reader_id=1,
            item_id=1,
            borrowed_at=date(2026, 10, 1),
            due_date=date(2026, 11, 1),
            returned_at=None,
            operator_id=9,
            operator_role=Role.LIBRARIAN,
        )
    )
    orm = session.query(LoanORM).filter_by(id=saved.id).first()
    assert orm.created_at == datetime(2026, 10, 1).isoformat()


def test_book_title_created_at_from_fixed_clock(session):
    repo = BookTitleRepositoryImpl(session, FixedClock(date(2026, 10, 1)))
    saved = repo.save(
        BookTitle(
            id=None,
            title="测试书名",
            authors="测试作者",
            isbn=ISBN("9787111111111"),
            publisher="测试社",
            category_code="CS",
            item_type=ItemType.CHINESE_BOOK,
        )
    )
    orm = session.query(BookTitleORM).filter_by(id=saved.id).first()
    assert orm.created_at == datetime(2026, 10, 1).isoformat()
