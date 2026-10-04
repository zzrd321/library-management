"""BorrowPolicy ORM ↔ 领域实体 Mapper。

依据：specs/05-domain-model.md §3.13；T-04 计划 E。
- to_domain：category(str→ReaderCategory 枚举)，updated_at(str→datetime)
- to_orm：category(ReaderCategory→.value 字符串)；**不写 updated_at** ——
  该列由 Repository.save 经 Clock 注入（"时间戳注入发生在 ORM 层，不在领域层"，
  borrow_policies.updated_at 无 Python 默认值，归 Repository 负责），此处留空由调用方补全，
  避免后续维护者误以为是漏写。
"""

from __future__ import annotations

from datetime import datetime

from src.domain.common.enums import ReaderCategory
from src.domain.policy.borrow_policy import BorrowPolicy
from src.infrastructure.orm_models.borrow_policy import BorrowPolicyORM


def to_domain(orm: BorrowPolicyORM) -> BorrowPolicy:
    return BorrowPolicy(
        category=ReaderCategory(orm.category),
        max_books=orm.max_books,
        loan_days=orm.loan_days,
        updated_at=datetime.fromisoformat(orm.updated_at) if orm.updated_at else None,
    )


def to_orm(policy: BorrowPolicy) -> BorrowPolicyORM:
    return BorrowPolicyORM(
        category=policy.category.value,
        max_books=policy.max_books,
        loan_days=policy.loan_days,
        # updated_at 故意不写：由 Repository.save 注入 clock.now().isoformat()
    )
