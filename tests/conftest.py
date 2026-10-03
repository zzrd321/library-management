"""Pytest 全局 fixture：隔离内存库 + FixedClock 注入。

依据：specs/07-architecture.md §2.5 / §3.1（集成测试用内存/独立测试库，不依赖开发库残留数据）。
"""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import StaticPool, create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.infrastructure import db
from src.infrastructure.clock import Clock, FixedClock


@pytest.fixture
def engine():
    """独立内存 SQLite 引擎，确保每个测试完全隔离。"""
    eng = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    db.Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def session(engine) -> Session:
    """绑定内存引擎的会话。"""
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
def app():
    """复用真实 FastAPI 应用，供接口测试。"""
    from src.main import app as fastapi_app

    return fastapi_app
