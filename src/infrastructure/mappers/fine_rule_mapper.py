"""FineRule ORM ↔ 领域实体 Mapper。

依据：specs/05-domain-model.md §3.14；T-05 计划 E。
- to_domain：item_type(str→ItemType 枚举)，daily_rate/cap(Money(分))，updated_at(str→datetime)
- to_orm：item_type(ItemType→.value)，daily_rate_cents/cap_cents(int)；
  **不写 updated_at** —— 该列由 Repository.save 经 Clock 注入（"时间戳注入发生在 ORM 层，
  不在领域层"，fine_rules.updated_at 无 Python 默认值，归 Repository 负责），此处留空由调用方补全，
  避免后续维护者误以为是漏写（与 policy_mapper 一致）。
"""

from __future__ import annotations

from datetime import datetime

from src.domain.common.enums import ItemType
from src.domain.common.money import Money
from src.domain.policy.fine_rule import FineRule
from src.infrastructure.orm_models.fine_rule import FineRuleORM


def to_domain(orm: FineRuleORM) -> FineRule:
    return FineRule(
        item_type=ItemType(orm.item_type),
        daily_rate=Money(orm.daily_rate_cents),
        cap=Money(orm.cap_cents),
        updated_at=datetime.fromisoformat(orm.updated_at) if orm.updated_at else None,
    )


def to_orm(rule: FineRule) -> FineRuleORM:
    return FineRuleORM(
        item_type=rule.item_type.value,
        daily_rate_cents=rule.daily_rate.cents,
        cap_cents=rule.cap.cents,
        # updated_at 故意不写：由 Repository.save 注入 clock.now().isoformat()
    )
