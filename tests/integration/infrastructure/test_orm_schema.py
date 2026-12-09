"""库表结构集成测试（T09：迁移到 MySQL 语义）。

SQLite 时代这里检查 ``sqlite_master`` 的部分索引 SQL；MySQL 没有部分索引，
改用「生成列 + 唯一索引」实现同样的业务唯一性，故断言改为：
- 13 张表存在（11 核心 + operation_logs / import_logs）；
- readers.reader_no 非空，唯一性由生成列 alive_reader_no 的唯一索引保证；
- 三个生成列（active_item_id / active_reader_id / active_key）存在且表达式含业务条件。
"""

from __future__ import annotations

from sqlalchemy import inspect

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
    "operation_logs",
    "import_logs",
}

# 生成列 → (表, 表达式中必须出现的片段)
GENERATED_COLUMNS = {
    "active_reader_id": ("borrow_cards", "CANCELLED"),
    "active_item_id": ("loans", "ACTIVE"),
    "active_key": ("reservations", "WAITING"),
    "alive_reader_no": ("readers", "deleted"),
    "alive_barcode": ("library_items", "deleted"),
}

UNIQUE_INDEXES = {
    "borrow_cards": "uq_cards_active_reader",
    "loans": "uq_loans_active_item",
    "reservations": "uq_reservations_active",
}


def _generated(engine) -> dict[tuple[str, str], str]:
    with engine.connect() as conn:
        rows = conn.exec_driver_sql(
            "SELECT TABLE_NAME, COLUMN_NAME, EXTRA, COALESCE(GENERATION_EXPRESSION, '') "
            "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()"
        ).fetchall()
    return {
        (t, c): expr
        for (t, c, extra, expr) in rows
        if "GENERATED" in (extra or "")
    }


def test_tables_exist(engine):
    assert EXPECTED_TABLES.issubset(set(inspect(engine).get_table_names()))


def test_readers_key_columns(engine):
    cols = {c["name"]: c for c in inspect(engine).get_columns("readers")}
    assert cols["reader_no"]["nullable"] is False
    assert cols["name"]["nullable"] is False

    # MySQL 的唯一性由生成列 alive_reader_no 承担（逻辑删除后可复用学号）
    with engine.connect() as conn:
        index_rows = conn.exec_driver_sql("SHOW INDEX FROM readers").fetchall()
    alive = [r for r in index_rows if r[2] == "uq_readers_alive_reader_no"]
    assert alive, "缺少唯一索引 uq_readers_alive_reader_no"
    assert all(r[1] == 0 for r in alive), "该索引必须是 UNIQUE"


def test_version_and_deleted_have_orm_default():
    # D-defaults-A：version / deleted 保留默认 0（无时钟语义）；时间戳列无 Python 默认。
    assert ReaderORM.__table__.c.deleted.default is not None
    assert ReaderORM.__table__.c.version.default is not None


def test_partial_uniqueness_via_generated_columns(engine):
    generated = _generated(engine)

    for column, (table, predicate) in GENERATED_COLUMNS.items():
        assert (table, column) in generated, f"{table}.{column} 生成列缺失"
        assert predicate in generated[(table, column)], (
            f"{table}.{column} 生成表达式不含 {predicate}: {generated[(table, column)]}"
        )


def test_unique_indexes_on_generated_columns(engine):
    for table, index_name in UNIQUE_INDEXES.items():
        with engine.connect() as conn:
            rows = conn.exec_driver_sql(f"SHOW INDEX FROM {table}").fetchall()
        hit = [r for r in rows if r[2] == index_name]
        assert hit, f"{table} 缺少唯一索引 {index_name}"
        assert all(r[1] == 0 for r in hit), f"{index_name} 必须是 UNIQUE"
