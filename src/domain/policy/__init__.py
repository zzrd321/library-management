"""领域策略包（借阅规则 / 罚款规则）。

依据：T-04 计划；specs/05-domain-model.md §3.13。本包属于领域层，禁止 import Web/ORM 框架。
"""

from src.domain.policy.borrow_policy import BorrowPolicy

__all__ = ["BorrowPolicy"]
