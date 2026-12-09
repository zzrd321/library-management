"""Pytest 全局 fixture：真实 MySQL 测试库 ``library_ms_test`` + FixedClock（T09）。

相对 SQLite 时代的改动：
- 测试库与开发库同源：结构由 ``db/mysql/01_schema.sql`` 创建（会话级一次），
  不再用 ``Base.metadata.create_all``，避免 ORM 元数据与 SQL 脚本漂移；
- 每个用例前 TRUNCATE 全部 13 张表（函数级隔离），用例间互不影响；
- 连接串来自 ``src.config.TEST_DATABASE_URL``，并**断言库名必须是 library_ms_test**，
  防止误清开发库。

依据：specs/15-test-plan.md；docs/team E 部分「测试库隔离」；T09。
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.config import TEST_DATABASE_URL
from src.infrastructure.clock import Clock, FixedClock

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.init_db import split_statements  # noqa: E402

SCHEMA_FILE = PROJECT_ROOT / "db" / "mysql" / "01_schema.sql"
# 允许多个会话并行时各用各的测试库（如 library_ms_test_a），
# 但必须以 library_ms_test 开头，绝不能指向开发库 library_ms。
EXPECTED_DB_PREFIX = "library_ms_test"

# 反外键依赖顺序，TRUNCATE 时关闭外键检查
ALL_TABLES = [
    "daily_stats",
    "import_logs",
    "operation_logs",
    "fine_records",
    "reservations",
    "loans",
    "library_items",
    "borrow_cards",
    "book_titles",
    "borrow_policies",
    "fine_rules",
    "librarians",
    "system_admins",
    "readers",
]


@pytest.fixture(scope="session")
def mysql_engine():
    """会话级引擎：断言测试库名 → 重建 13 张表 → 全程复用。"""
    engine = create_engine(
        TEST_DATABASE_URL,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=0,
        future=True,
    )
    with engine.connect() as conn:
        current = conn.exec_driver_sql("SELECT DATABASE()").scalar_one()
    if not (current or "").startswith(EXPECTED_DB_PREFIX):
        engine.dispose()
        raise RuntimeError(
            f"测试必须连接 {EXPECTED_DB_PREFIX}* 系列测试库，当前为 {current!r}；"
            f"请检查 TEST_DATABASE_URL / TEST_DB_NAME 环境变量"
        )

    statements = split_statements(SCHEMA_FILE.read_text(encoding="utf-8"))
    with engine.begin() as conn:
        for stmt in statements:
            # 文件末尾的自检 SELECT 只服务于手工执行，这里跳过（其 LIKE 百分号会被
            # 驱动当作参数占位符处理）
            if stmt.lstrip().upper().startswith("SELECT"):
                continue
            conn.exec_driver_sql(stmt)

    yield engine
    engine.dispose()


@pytest.fixture
def engine(mysql_engine):
    """函数级隔离：清空全部表后复用同一测试库（比每例建库快一个数量级）。"""
    with mysql_engine.begin() as conn:
        # 元数据锁等待上限：万一有遗留事务，10 秒失败而不是挂几分钟
        conn.exec_driver_sql("SET SESSION lock_wait_timeout = 10")
        conn.exec_driver_sql("SET SESSION innodb_lock_wait_timeout = 10")
        conn.exec_driver_sql("SET FOREIGN_KEY_CHECKS = 0")
        for table in ALL_TABLES:
            conn.exec_driver_sql(f"TRUNCATE TABLE `{table}`")
        conn.exec_driver_sql("SET FOREIGN_KEY_CHECKS = 1")
    return mysql_engine


@pytest.fixture
def session(engine) -> Session:
    """绑定测试库的会话（调用方负责 commit / rollback）。"""
    SessionLocal = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, future=True
    )
    sess = SessionLocal()
    try:
        yield sess
    finally:
        sess.close()


@pytest.fixture
def clock() -> Clock:
    """注入固定系统日期，保证 due_date / 逾期 / 保留期计算确定性。"""
    return FixedClock(date(2026, 10, 1))


@pytest.fixture
def parents(session):
    """最小父行集合（T09）：MySQL 外键生效后，仓库/DB 测试必须先把父行落库。

    id 约定（测试直接引用这些 id）：
    - readers 1..10、book_titles 1..50、library_items 1..10；
    - loans 1：挂在 item 10 上且已归还（RETURNED），不占用任何 ACTIVE 槽位，
      供 fine_records.loan_id=1 的外键使用。
    提交而非 flush：测试中途 rollback（如断言 IntegrityError 后）不会丢掉父行。
    """
    from datetime import datetime

    from src.infrastructure.orm_models.book_title import BookTitleORM
    from src.infrastructure.orm_models.library_item import LibraryItemORM
    from src.infrastructure.orm_models.loan import LoanORM
    from src.infrastructure.orm_models.reader import ReaderORM

    for i in range(1, 11):
        session.add(
            ReaderORM(
                id=i,
                reader_no=f"BASE{i:04d}",
                name=f"基础读者{i}",
                reader_category="UNDERGRADUATE",
                contact=f"1380000{i:04d}",
                registered_at=date(2026, 9, 1),
            )
        )
    for i in range(1, 401):
        session.add(
            BookTitleORM(
                id=i,
                title=f"基础书目{i}",
                authors="基础作者",
                item_type="CHINESE_BOOK",
                created_at=datetime(2026, 9, 1, 8, 0),
            )
        )
    for i in range(1, 11):
        session.add(
            LibraryItemORM(
                id=i,
                barcode=f"BASE-B{i:04d}",
                # 统一挂到 title 1：避免与用例自建的「title_id=10/20/30/40」副本
                # 同时出现在 find_available_by_title(10) 里
                title_id=1,
                item_type="CHINESE_BOOK",
                status="AVAILABLE",
            )
        )
    session.flush()
    session.add(
        LoanORM(
            id=1,
            reader_id=10,
            item_id=10,
            borrowed_at=date(2026, 1, 1),
            due_date=date(2026, 1, 31),
            returned_at=date(2026, 2, 1),
            status="RETURNED",
            operator_id=1,
            operator_role="LIBRARIAN",
            created_at=datetime(2026, 1, 1, 9, 0),
        )
    )
    session.commit()
    yield


@pytest.fixture
def app():
    """复用真实 FastAPI 应用，供接口测试。"""
    from src.main import app as fastapi_app

    return fastapi_app
