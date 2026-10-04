"""集成测试 fixture（tests/integration/infrastructure 子树本地 conftest）。

依据：T-03a 计划「修正 4 选项 B」——根 tests/conftest.py 不在本任务允许改动范围内，
故在此子树提供本地 engine/session fixture，覆盖根 conftest 的同名 fixture。
关键点：必须在 Base.metadata.create_all 之前 import src.infrastructure.orm_models，
以将 11 张表注册到 Base.metadata（否则建出的库为空）。

T-03b 的 Repository 集成测试将复用本子树 conftest（同目录或子目录），保持表注册一致。
"""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.infrastructure import orm_models  # noqa: F401  注册 11 张表
from src.infrastructure.db import Base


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
