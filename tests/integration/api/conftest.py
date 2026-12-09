"""API 层集成测试 fixture（T09 起复用根 conftest 的 MySQL engine/session）。

- ``seed``：写入 5 条借阅规则 + 5 条罚款规则（Repository 路径）；
- ``client``：覆盖 get_session / get_clock，注入 MySQL 会话与 FixedClock。
"""

from __future__ import annotations

from datetime import date

import pytest
from fastapi.testclient import TestClient

from src.api.dependencies import get_clock, get_session
from src.infrastructure.clock import FixedClock
from src.infrastructure.seed import seed_database
from src.main import app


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
