"""FineRule ORM ↔ 领域实体 Mapper。

依据：specs/05-domain-model.md §3.14；T-05 计划 E。
MySQL 适配（T07）：updated_at 为 DATETIME 列，to_domain 直接取 datetime。
to_orm **不写 updated_at** —— 由 Repository.save 经 Clock 注入（与 policy_mapper 一致）。
"""

from __future__ import annotations

from src.domain.common.enums import ItemType
from src.domain.common.money import Money
from src.domain.policy.fine_rule import FineRule
from src.infrastructure.orm_models.fine_rule import FineRuleORM


def to_domain(orm: FineRuleORM) -> FineRule:
    return FineRule(
        item_type=ItemType(orm.item_type),
        daily_rate=Money(orm.daily_rate_cents),
        cap=Money(orm.cap_cents),
        updated_at=orm.updated_at,
    )


def to_orm(rule: FineRule) -> FineRuleORM:
    return FineRuleORM(
        item_type=rule.item_type.value,
        daily_rate_cents=rule.daily_rate.cents,
        cap_cents=rule.cap.cents,
        # updated_at 故意不写：由 Repository.save 注入 clock.now()
    )
