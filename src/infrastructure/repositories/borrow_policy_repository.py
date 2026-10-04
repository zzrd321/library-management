"""BorrowPolicyRepository 实现（SQLAlchemy）。

依据：T-04 计划 D；specs/13-database-design.md §2.9。BorrowPolicy 是策略对象，
无 deleted 字段（不逻辑删除）。save 时无论新建/更新都刷新 updated_at（归 Clock 注入）。

事务边界：本实现不主动 commit / rollback（C 约束），Session 由应用服务层（T-06+）注入。
时钟边界：所有时间戳经 Clock 接口获取，禁止直接调用 date.today / datetime.now。
"""

from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select

from src.domain.common.enums import ReaderCategory
from src.domain.policy.borrow_policy import BorrowPolicy
from src.domain.repository.borrow_policy_repository import BorrowPolicyRepository
from src.infrastructure.clock import Clock
from src.infrastructure.mappers.policy_mapper import to_domain, to_orm
from src.infrastructure.orm_models.borrow_policy import BorrowPolicyORM
from src.infrastructure.repositories._base import persist


class BorrowPolicyRepositoryImpl(BorrowPolicyRepository):
    def __init__(self, session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get_by_category(self, category: ReaderCategory) -> "Optional[BorrowPolicy]":
        orm = self._session.execute(
            select(BorrowPolicyORM).where(BorrowPolicyORM.category == category.value)
        ).scalar_one_or_none()
        return to_domain(orm) if orm is not None else None

    def find_all(self) -> "List[BorrowPolicy]":
        orms = self._session.execute(select(BorrowPolicyORM)).scalars().all()
        return [to_domain(o) for o in orms]

    def save(self, policy: BorrowPolicy) -> BorrowPolicy:
        orm = to_orm(policy)
        # 规则变更即刷新 updated_at（新建与更新均覆盖）
        orm.updated_at = self._clock.now().isoformat()
        # 同 category 视为同一条策略：查现存行并把其主键赋给新 orm，
        # 使 _base.persist 走「更新」路径，保证唯一约束 uq_policies_category 下不重复插入。
        existing = self._session.execute(
            select(BorrowPolicyORM).where(BorrowPolicyORM.category == policy.category.value)
        ).scalar_one_or_none()
        if existing is not None:
            orm.id = existing.id
        persist(self._session, orm, BorrowPolicyORM)
        saved = self._session.get(BorrowPolicyORM, orm.id)
        return to_domain(saved)
