"""BorrowPolicyRepository 集成测试（T-04 实现后）。

覆盖：save+get_by_category 往返；find_all；同 category 重复保存为更新（unique 生效）；
updated_at 由 Clock 注入；policy_mapper 双向转换。
复用本目录 conftest 的 engine / session fixture（已注册 11 张表）。
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.domain.common.enums import ReaderCategory
from src.domain.policy.borrow_policy import BorrowPolicy
from src.infrastructure.clock import FixedClock
from src.infrastructure.mappers.policy_mapper import to_domain, to_orm
from src.infrastructure.orm_models.borrow_policy import BorrowPolicyORM
from src.infrastructure.repositories import BorrowPolicyRepositoryImpl
from src.infrastructure.seed import seed_database


def _make(category: ReaderCategory, max_books: int, loan_days: int) -> BorrowPolicy:
    return BorrowPolicy(category=category, max_books=max_books, loan_days=loan_days)


def test_save_and_get_by_category(session) -> None:
    repo = BorrowPolicyRepositoryImpl(session, FixedClock(date(2026, 10, 1)))
    repo.save(_make(ReaderCategory.UNDERGRADUATE, 5, 30))
    got = repo.get_by_category(ReaderCategory.UNDERGRADUATE)
    assert got is not None
    assert got.category == ReaderCategory.UNDERGRADUATE
    assert got.max_books == 5
    assert got.loan_days == 30


def test_find_all_after_seed(session) -> None:
    repo = BorrowPolicyRepositoryImpl(session, FixedClock(date(2026, 10, 1)))
    for cat, (mb, ld) in [
        (ReaderCategory.JUNIOR_COLLEGE, (3, 30)),
        (ReaderCategory.UNDERGRADUATE, (5, 30)),
        (ReaderCategory.POSTGRADUATE, (10, 60)),
        (ReaderCategory.DOCTORAL, (15, 60)),
        (ReaderCategory.TEACHER, (20, 90)),
    ]:
        repo.save(_make(cat, mb, ld))
    assert len(repo.find_all()) == 5


def test_save_same_category_updates_not_inserts(session) -> None:
    repo = BorrowPolicyRepositoryImpl(session, FixedClock(date(2026, 10, 1)))
    repo.save(_make(ReaderCategory.UNDERGRADUATE, 5, 30))
    repo.save(_make(ReaderCategory.UNDERGRADUATE, 7, 45))  # 更新同一条
    got = repo.get_by_category(ReaderCategory.UNDERGRADUATE)
    assert got.max_books == 7
    assert got.loan_days == 45
    # 唯一约束 uq_policies_category 生效：仍仅 1 行
    rows = session.execute(select(BorrowPolicyORM)).scalars().all()
    assert len(rows) == 1


def test_updated_at_injected_by_clock(session) -> None:
    clock = FixedClock(date(2026, 10, 1))
    repo = BorrowPolicyRepositoryImpl(session, clock)
    repo.save(_make(ReaderCategory.TEACHER, 20, 90))
    orm = session.execute(
        select(BorrowPolicyORM).where(
            BorrowPolicyORM.category == ReaderCategory.TEACHER.value
        )
    ).scalar_one()
    assert orm.updated_at == clock.now().isoformat()
    assert orm.updated_at == "2026-10-01T00:00:00"


def test_mapper_round_trip() -> None:
    policy = _make(ReaderCategory.DOCTORAL, 15, 60)
    orm = to_orm(policy)
    assert orm.category == "DOCTORAL"
    assert orm.max_books == 15
    assert orm.loan_days == 60
    # to_orm 故意不写 updated_at；模拟持久化行补入该列
    orm.updated_at = "2026-10-01T00:00:00"
    back = to_domain(orm)
    assert back.category == ReaderCategory.DOCTORAL
    assert back.max_books == 15
    assert back.loan_days == 60
    assert back.updated_at == datetime(2026, 10, 1, 0, 0, 0)


def test_seed_is_idempotent(engine) -> None:
    # 连续调用 seed_database 两次，borrow_policies 仍为 5 条（幂等）
    seed_database(engine)
    seed_database(engine)
    with Session(engine) as s:
        rows = s.execute(select(BorrowPolicyORM)).scalars().all()
    assert len(rows) == 5
    categories = {r.category for r in rows}
    assert categories == {
        ReaderCategory.JUNIOR_COLLEGE.value,
        ReaderCategory.UNDERGRADUATE.value,
        ReaderCategory.POSTGRADUATE.value,
        ReaderCategory.DOCTORAL.value,
        ReaderCategory.TEACHER.value,
    }
