"""MySQL 数据库引擎与会话工厂（基础设施层）。

依据：docs/team 第二部分 T06；specs/07-architecture.md §2.4 / §3.1；
      specs/13-database-design.md（并发与连接要求）。

相对原 SQLite 版本的改动（T06）：
- 驱动改为 ``mysql+pymysql``，字符集 utf8mb4；
- 删除 ``check_same_thread`` 与 ``PRAGMA journal_mode`` / ``PRAGMA foreign_keys``
  （MySQL 的外键始终生效，无需会话级开关）；
- 开启 ``pool_pre_ping`` 与 ``pool_recycle``：避免 MySQL ``wait_timeout`` 造成的
  陈旧连接（原 SQLite 无连接池语义）；
- 连接参数集中在 ``src/config.py``，支持环境变量覆盖。

注意：表结构以 ``db/mysql/01_schema.sql`` 为唯一事实来源，
``init_db()`` 仅保留给旧测试夹具过渡使用（T07/T08 后由 ``scripts/init_db.py`` 取代）。
"""

from __future__ import annotations

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from src.config import (
    DATABASE_URL,
    DB_MAX_OVERFLOW,
    DB_POOL_RECYCLE,
    DB_POOL_SIZE,
)


class Base(DeclarativeBase):
    """所有 ORM 模型的声明基类（定义于基础设施层）。

    domain 层不直接引用本基类，仅通过 Repository 抽象接口与持久化解耦。
    """


DEFAULT_DATABASE_URL = DATABASE_URL


def create_engine_and_session(
    url: str = DEFAULT_DATABASE_URL,
) -> tuple[Engine, sessionmaker[Session]]:
    """创建 MySQL 引擎与会话工厂。

    - ``pool_pre_ping``：取连接前探活，避免服务空闲后首个请求报 "MySQL server has gone away"；
    - ``pool_recycle=1800``：小于 MySQL 默认 ``wait_timeout``（28800s），双保险；
    - ``utf8mb4``：由 URL 的 ``charset`` 参数声明，保证中文与 emoji 可写。
    """
    engine = create_engine(
        url,
        pool_pre_ping=True,
        pool_recycle=DB_POOL_RECYCLE,
        pool_size=DB_POOL_SIZE,
        max_overflow=DB_MAX_OVERFLOW,
        pool_timeout=30,
        future=True,
    )
    SessionLocal = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, future=True
    )
    return engine, SessionLocal


def init_db(engine: Engine) -> None:
    """**已下线（T07）**：表结构以 ``db/mysql/01_schema.sql`` 为唯一事实来源。

    原 ``Base.metadata.create_all(engine)`` 已删除，原因：
    - ORM 元数据不再参与建表，避免与 SQL 脚本产生第二套结构；
    - SQLite 时代的部分索引（``sqlite_where``）与 TEXT 日期不得混入 MySQL 库。

    空库重建请使用 ``db/mysql/00_create_db.sql`` + ``01_schema.sql``，
    或 T08 提供的 ``scripts/init_db.py``。
    """
    raise RuntimeError(
        "init_db() 已下线（T07）：请用 db/mysql/01_schema.sql 或 scripts/init_db.py 建库"
    )
