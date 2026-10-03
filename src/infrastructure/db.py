"""SQLite 数据库引擎与会话工厂（基础设施层）。

依据：specs/07-architecture.md §2.4 / §3.1 / §6；specs/13-database-design.md（WAL、外键、并发）。
本模块属于基础设施层，可依赖 SQLAlchemy；domain 层只依赖 Repository 抽象接口，不感知此处的基类与引擎。
"""

from __future__ import annotations

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """所有 ORM 模型的声明基类（定义于基础设施层）。

    domain 层不直接引用本基类，仅通过 Repository 抽象接口与持久化解耦。
    """


DEFAULT_DATABASE_URL = "sqlite:///./library.db"


def create_engine_and_session(
    url: str = DEFAULT_DATABASE_URL,
) -> tuple[Engine, sessionmaker[Session]]:
    """创建 SQLite 引擎与会话工厂。

    - ``check_same_thread=False``：允许跨线程访问（并发借阅测试 TC-016 需要）。
    - 开启 WAL 日志模式（13-database-design.md §6 持久化/并发要求）；内存库不支持 WAL 时静默跳过。
    - 启用外键约束（SQLite 默认关闭，需显式 PRAGMA）。
    """
    engine = create_engine(
        url,
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA journal_mode=WAL")
        except Exception:
            pass
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    SessionLocal = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, future=True
    )
    return engine, SessionLocal


def init_db(engine: Engine) -> None:
    """幂等创建全部表。供 seed 脚本与测试 fixture 显式调用。

    注意：调用前应确保各 ORM 模型已导入并注册到 ``Base.metadata``
    （T-03 起由 ``src.infrastructure.orm_models`` 负责；当前无模型，调用仅保证接口就绪）。
    """
    Base.metadata.create_all(engine)
