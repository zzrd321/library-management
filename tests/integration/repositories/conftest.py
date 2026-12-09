"""tests/integration/repositories 子树（T09 起）。

原文件在 SQLite 时代自带 engine/session fixture。迁移 MySQL 后统一复用
根 ``tests/conftest.py`` 的 fixture（``library_ms_test`` + 每例 TRUNCATE）。

MySQL 会真正校验外键，故本子树每个用例自动预置最小父行集合（见根 conftest
的 ``parents``）：readers 1..10、book_titles 1..50、library_items 1..10，
以及一条已归还的 loan 1。
"""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _auto_parents(parents):
    """仓库测试自动带父行，避免 1452 外键错误掩盖被测逻辑。"""
    yield
