"""FineRuleRepository 实现（SQLAlchemy）。

依据：T-05 计划 D；specs/13-database-design.md §2.10。FineRule 是策略对象，
无 deleted 字段（不逻辑删除）。save 时无论新建/更新都刷新 updated_at（归 Clock 注入）。

事务边界：本实现不主动 commit / rollback（C 约束），Session 由应用服务层（T-06+）注入。
时钟边界：所有时间戳经 Clock 接口获取，禁止直接调用 date.today / datetime.now。
"""

from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select

from src.domain.common.enums import ItemType
from src.domain.policy.fine_rule import FineRule
from src.domain.repository.fine_rule_repository import FineRuleRepository
from src.infrastructure.clock import Clock
from src.infrastructure.mappers.fine_rule_mapper import to_domain, to_orm
from src.infrastructure.orm_models.fine_rule import FineRuleORM
from src.infrastructure.repositories._base import persist


class FineRuleRepositoryImpl(FineRuleRepository):
    def __init__(self, session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get_by_item_type(self, item_type: ItemType) -> "Optional[FineRule]":
        orm = self._session.execute(
            select(FineRuleORM).where(FineRuleORM.item_type == item_type.value)
        ).scalar_one_or_none()
        return to_domain(orm) if orm is not None else None

    def find_all(self) -> "List[FineRule]":
        orms = self._session.execute(select(FineRuleORM)).scalars().all()
        return [to_domain(o) for o in orms]

    def save(self, rule: FineRule) -> FineRule:
        orm = to_orm(rule)
        # 规则变更即刷新 updated_at（新建与更新均覆盖）
        orm.updated_at = self._clock.now().isoformat()
        # 同 item_type 视为同一条策略：查现存行并把其主键赋给新 orm，
        # 使 _base.persist 走「更新」路径，保证唯一约束下不重复插入。
        existing = self._session.execute(
            select(FineRuleORM).where(FineRuleORM.item_type == rule.item_type.value)
        ).scalar_one_or_none()
        if existing is not None:
            orm.id = existing.id
        persist(self._session, orm, FineRuleORM)
        saved = self._session.get(FineRuleORM, orm.id)
        return to_domain(saved)
