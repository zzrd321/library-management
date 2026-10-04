"""ORM schema 集成测试：11 张表、关键约束、3 条部分唯一索引。"""

from __future__ import annotations

from sqlalchemy import inspect, text

from src.infrastructure.db import Base
from src.infrastructure.orm_models.reader import ReaderORM

EXPECTED_TABLES = {
    "readers",
    "borrow_cards",
    "librarians",
    "system_admins",
    "book_titles",
    "library_items",
    "loans",
    "reservations",
    "borrow_policies",
    "fine_rules",
    "fine_records",
}

PARTIAL_INDEXES = {
    "uq_cards_active_reader": "borrow_cards",
    "uq_loans_active_item": "loans",
    "uq_reservations_active": "reservations",
}


def test_eleven_tables_exist(engine):
    assert EXPECTED_TABLES.issubset(set(inspect(engine).get_table_names()))


def test_readers_key_columns(engine):
    cols = {c["name"]: c for c in inspect(engine).get_columns("readers")}
    assert cols["reader_no"]["nullable"] is False
    assert cols["name"]["nullable"] is False
    # 列级 UNIQUE 在 SQLite 反射中表现为 unique constraint，而非命名索引。
    uniques = inspect(engine).get_unique_constraints("readers")
    assert any(uc["column_names"] == ["reader_no"] for uc in uniques)


def test_version_and_deleted_have_orm_default():
    # D-defaults-A：version / deleted 保留默认 0（无时钟语义）；时间戳列无 Python 默认。
    assert ReaderORM.__table__.c.deleted.default is not None
    assert ReaderORM.__table__.c.version.default is not None


def test_three_partial_indexes_registered(engine):
    for name, table in PARTIAL_INDEXES.items():
        names = [i["name"] for i in inspect(engine).get_indexes(table)]
        assert name in names


def test_partial_index_predicates(engine):
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT name, sql FROM sqlite_master WHERE type='index' "
                "AND name IN ('uq_cards_active_reader','uq_loans_active_item','uq_reservations_active')"
            )
        ).fetchall()
    sqls = {r[0]: r[1] for r in rows}
    assert "deleted = 0 AND status <> 'CANCELLED'" in sqls["uq_cards_active_reader"]
    assert "status = 'ACTIVE'" in sqls["uq_loans_active_item"]
    assert "status IN ('WAITING', 'READY')" in sqls["uq_reservations_active"]
