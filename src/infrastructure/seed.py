"""种子数据（基础设施层）。

依据：specs/07-architecture.md §2.4；specs/16-tasks.md。
- 借阅规则（BorrowPolicy，按读者类型 5 条）：T-04（BR-002）
- 罚款规则（FineRule，按借出物类型 5 条）：T-05（尚未实现）

seed_database 幂等：先 init_db 建表；若 borrow_policies 已有记录则跳过，
否则写入 5 条默认规则（经 BorrowPolicyRepositoryImpl + SystemClock）。
其余表（readers / titles / items / admins）暂不写（后续任务）。
"""

from __future__ import annotations

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from src.domain.common.enums import ItemType, ReaderCategory
from src.domain.common.money import Money
from src.domain.policy.borrow_policy import BorrowPolicy
from src.domain.policy.fine_rule import FineRule
from src.infrastructure import orm_models  # noqa: F401  注册全部 11 张表
from src.infrastructure.clock import SystemClock
from src.infrastructure.db import Base, init_db
from src.infrastructure.orm_models.borrow_policy import BorrowPolicyORM
from src.infrastructure.orm_models.fine_rule import FineRuleORM
from src.infrastructure.repositories.borrow_policy_repository import (
    BorrowPolicyRepositoryImpl,
)
from src.infrastructure.repositories.fine_rule_repository import (
    FineRuleRepositoryImpl,
)

# BR-002 默认借阅规则矩阵（category → (max_books, loan_days)）
_DEFAULT_BORROW_POLICIES: dict[ReaderCategory, tuple[int, int]] = {
    ReaderCategory.JUNIOR_COLLEGE: (3, 30),
    ReaderCategory.UNDERGRADUATE: (5, 30),
    ReaderCategory.POSTGRADUATE: (10, 60),
    ReaderCategory.DOCTORAL: (15, 60),
    ReaderCategory.TEACHER: (20, 90),
}

# BR-003 / BR-004 默认罚款规则矩阵（item_type → (daily_rate_cents, cap_cents)）
_DEFAULT_FINE_RULES: dict[ItemType, tuple[int, int]] = {
    ItemType.CHINESE_BOOK: (20, 5000),
    ItemType.FOREIGN_BOOK: (50, 5000),
    ItemType.CHINESE_MAGAZINE: (10, 5000),
    ItemType.FOREIGN_MAGAZINE: (20, 5000),
    ItemType.THESIS: (50, 5000),
}


def seed_database(engine: Engine) -> None:
    """初始化数据库并写入默认种子数据（幂等）。"""
    init_db(engine)  # 建表（含全部 11 张表，依赖 orm_models 注册）

    with Session(engine) as session:
        # 幂等：若 borrow_policies 已有记录，跳过避免重复写入
        existing_count = session.execute(
            select(func.count()).select_from(BorrowPolicyORM)
        ).scalar_one()
        if existing_count == 0:
            repo = BorrowPolicyRepositoryImpl(session, SystemClock())
            for category, (max_books, loan_days) in _DEFAULT_BORROW_POLICIES.items():
                repo.save(
                    BorrowPolicy(
                        category=category, max_books=max_books, loan_days=loan_days
                    )
                )

        # 幂等：若 fine_rules 已有记录，跳过避免重复写入
        existing_fine = session.execute(
            select(func.count()).select_from(FineRuleORM)
        ).scalar_one()
        if existing_fine == 0:
            fine_repo = FineRuleRepositoryImpl(session, SystemClock())
            for item_type, (rate_cents, cap_cents) in _DEFAULT_FINE_RULES.items():
                fine_repo.save(
                    FineRule(
                        item_type=item_type,
                        daily_rate=Money(rate_cents),
                        cap=Money(cap_cents),
                    )
                )

        session.commit()  # 种子脚本自行落地；Repository 方法本身不 commit（C 约束）


if __name__ == "__main__":
    from src.infrastructure.db import create_engine_and_session

    engine, _ = create_engine_and_session()
    seed_database(engine)
    print("Seed data loaded successfully.")
