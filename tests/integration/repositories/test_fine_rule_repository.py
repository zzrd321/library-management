"""FineRuleRepository 集成测试（T-05 实现后）。

覆盖：save+get_by_item_type 往返；find_all；同 item_type 重复保存为更新（唯一约束生效）；
updated_at 由 Clock 注入；fine_rule_mapper 双向转换；种子幂等。
复用本目录 conftest 的 engine / session fixture（已注册 11 张表）。
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.domain.common.enums import ItemType
from src.domain.common.money import Money
from src.domain.policy.fine_rule import FineRule
from src.infrastructure.clock import FixedClock
from src.infrastructure.mappers.fine_rule_mapper import to_domain, to_orm
from src.infrastructure.orm_models.fine_rule import FineRuleORM
from src.infrastructure.repositories import FineRuleRepositoryImpl
from src.infrastructure.seed import seed_database


def _make(item_type: ItemType, rate_cents: int, cap_cents: int) -> FineRule:
    return FineRule(
        item_type=item_type,
        daily_rate=Money(rate_cents),
        cap=Money(cap_cents),
    )


def test_save_and_get_by_item_type(session) -> None:
    repo = FineRuleRepositoryImpl(session, FixedClock(date(2026, 10, 1)))
    repo.save(_make(ItemType.CHINESE_BOOK, 20, 5000))
    got = repo.get_by_item_type(ItemType.CHINESE_BOOK)
    assert got is not None
    assert got.item_type == ItemType.CHINESE_BOOK
    assert got.daily_rate == Money(20)
    assert got.cap == Money(5000)


def test_find_all_after_seed(session) -> None:
    repo = FineRuleRepositoryImpl(session, FixedClock(date(2026, 10, 1)))
    for it, (rc, cc) in [
        (ItemType.CHINESE_BOOK, (20, 5000)),
        (ItemType.FOREIGN_BOOK, (50, 5000)),
        (ItemType.CHINESE_MAGAZINE, (10, 5000)),
        (ItemType.FOREIGN_MAGAZINE, (20, 5000)),
        (ItemType.THESIS, (50, 5000)),
    ]:
        repo.save(_make(it, rc, cc))
    assert len(repo.find_all()) == 5


def test_save_same_item_type_updates_not_inserts(session) -> None:
    repo = FineRuleRepositoryImpl(session, FixedClock(date(2026, 10, 1)))
    repo.save(_make(ItemType.CHINESE_BOOK, 20, 5000))
    repo.save(_make(ItemType.CHINESE_BOOK, 35, 8000))  # 更新同一条
    got = repo.get_by_item_type(ItemType.CHINESE_BOOK)
    assert got.daily_rate == Money(35)
    assert got.cap == Money(8000)
    rows = session.execute(select(FineRuleORM)).scalars().all()
    assert len(rows) == 1


def test_updated_at_injected_by_clock(session) -> None:
    clock = FixedClock(date(2026, 10, 1))
    repo = FineRuleRepositoryImpl(session, clock)
    repo.save(_make(ItemType.THESIS, 50, 5000))
    orm = session.execute(
        select(FineRuleORM).where(FineRuleORM.item_type == ItemType.THESIS.value)
    ).scalar_one()
    assert orm.updated_at == clock.now().isoformat()
    assert orm.updated_at == "2026-10-01T00:00:00"


def test_mapper_round_trip() -> None:
    rule = _make(ItemType.FOREIGN_BOOK, 50, 5000)
    orm = to_orm(rule)
    assert orm.item_type == "FOREIGN_BOOK"
    assert orm.daily_rate_cents == 50
    assert orm.cap_cents == 5000
    # to_orm 故意不写 updated_at；模拟持久化行补入该列
    orm.updated_at = "2026-10-01T00:00:00"
    back = to_domain(orm)
    assert back.item_type == ItemType.FOREIGN_BOOK
    assert back.daily_rate == Money(50)
    assert back.cap == Money(5000)
    assert back.updated_at == datetime(2026, 10, 1, 0, 0, 0)


def test_seed_is_idempotent(engine) -> None:
    # 连续调用 seed_database 两次，fine_rules 仍为 5 条（幂等）
    seed_database(engine)
    seed_database(engine)
    with Session(engine) as s:
        rows = s.execute(select(FineRuleORM)).scalars().all()
    assert len(rows) == 5
    types = {r.item_type for r in rows}
    assert types == {
        ItemType.CHINESE_BOOK.value,
        ItemType.FOREIGN_BOOK.value,
        ItemType.CHINESE_MAGAZINE.value,
        ItemType.FOREIGN_MAGAZINE.value,
        ItemType.THESIS.value,
    }
