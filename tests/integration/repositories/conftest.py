"""Repository 集成测试 fixture（tests/integration/repositories 子树本地 conftest）。

依据：T-03b 计划 G。兄弟目录 infrastructure/conftest 的 fixture 不会自动共享到本目录，
故在此独立提供 engine / session fixture，并在 Base.metadata.create_all 前 import
src.infrastructure.orm_models 以注册全部 11 张表（否则建出的库为空）。
事务由应用服务层管理（C 约束）；本 fixture 不 commit，测试内 flush 即触发 DB 约束校验。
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
