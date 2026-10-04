"""T-06 集成测试 fixture（API 层）。

依据：T-06 计划。engine 用 :memory: + StaticPool 共享同一连接；session / client
经 app.dependency_overrides 注入，便于确定性测试（FixedClock 注入系统日期）。
"""

from __future__ import annotations

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.api.dependencies import get_clock, get_session
from src.infrastructure import orm_models  # noqa: F401  注册 11 张表
from src.infrastructure.clock import FixedClock
from src.infrastructure.db import Base, init_db
from src.infrastructure.seed import seed_database
from src.main import app


@pytest.fixture
def engine():
    eng = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def session(engine):
    SessionLocal = sessionmaker(bind=engine, autoflush=False, future=True)
    sess = SessionLocal()
    try:
        yield sess
    finally:
        sess.close()


@pytest.fixture
def seed(engine):
    seed_database(engine)


@pytest.fixture
def client(engine, session, seed):
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_clock] = lambda: FixedClock(date(2026, 10, 1))
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
