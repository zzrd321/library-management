"""罚款计算领域服务（BR-003、BR-004、BR-013、BR-017）。

依据：specs/05-domain-model.md §3.15；specs/09-design-model.md §3.8（UC-015）、§4.5。
FineCalculator 是纯函数领域服务：
- 不依赖 Repository / Session / Clock / 数据库；
- 金额全程以 Money（分）计算，不经 float；
- 规则缺失时抛 ConfigurationError（不返回默认值、不静默跳过）。
"""

from __future__ import annotations

from datetime import date
from typing import List, Optional, Tuple

from src.domain.common.enums import ItemType
from src.domain.common.errors import ConfigurationError
from src.domain.common.money import Money
from src.domain.model.loan import Loan
from src.domain.policy.fine_rule import FineRule


class FineCalculator:
    @staticmethod
    def overdue_days(loan: Loan, return_date: date) -> int:
        """逾期天数（自然日，不足一天不计，BR-017）。"""
        return max(0, (return_date - loan.due_date).days)

    @staticmethod
    def calculate(
        loan: Loan, return_date: date, rule: FineRule
    ) -> "Optional[Money]":
        """计算单条借阅的逾期罚款；未超期返回 None（不是 Money(0)）。"""
        days = FineCalculator.overdue_days(loan, return_date)
        if days <= 0:
            return None
        amount = rule.daily_rate * days
        return rule.capped(amount)  # 应用封顶（BR-004），复用 Money.capped

    @staticmethod
    def calculate_for_reader(
        loans_with_type: "List[Tuple[Loan, ItemType]]",
        rules: "List[FineRule]",
        return_date: date,
    ) -> "List[Tuple[Loan, Money]]":
        """批量计算读者名下各借阅的逾期罚款（仅超期者入结果）。

        ``loans_with_type`` 为 (Loan, ItemType) 元组列表：因 Loan 实体本身无
        item_type 字段，由调用方（T-08）在传入前按 item_id → LibraryItem.item_type 分组。
        规则缺失（某 item_type 在 rules 中找不到）→ 抛 ConfigurationError。
        """
        rule_by_type = {rule.item_type: rule for rule in rules}
        results: "List[Tuple[Loan, Money]]" = []
        for loan, item_type in loans_with_type:
            rule = rule_by_type.get(item_type)
            if rule is None:
                raise ConfigurationError(
                    f"missing fine rule for item_type={item_type.value}"
                )
            amount = FineCalculator.calculate(loan, return_date, rule)
            if amount is not None:
                results.append((loan, amount))
        return results
