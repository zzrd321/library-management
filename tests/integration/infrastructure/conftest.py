"""tests/integration/infrastructure 子树（T09 起）。

原文件在 SQLite 时代自带 engine/session fixture。迁移 MySQL 后统一复用
根 ``tests/conftest.py`` 的 fixture（``library_ms_test`` + 每例 TRUNCATE），
并在每个用例前预置最小父行集合（外键校验所需）。
"""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _auto_parents(parents):
    yield
