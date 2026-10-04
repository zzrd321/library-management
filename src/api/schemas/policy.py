"""规则维护请求/响应 DTO（Pydantic v2）。

依据：specs/14-api-spec.md §2.11（维护规则）。金额字段：请求以「元」(float) 收，
响应以「元」(float) 出；分↔元转换在 Controller 层完成（见 policy router）。
请求枚举字段用 str，由 Controller 转领域枚举（项目约定 T-06）。
"""

from __future__ import annotations

from pydantic import BaseModel

from src.domain.common.enums import ItemType, ReaderCategory


class SaveBorrowPolicyRequest(BaseModel):
    category: str
    max_books: int
    loan_days: int


class BorrowPolicyView(BaseModel):
    category: ReaderCategory
    max_books: int
    loan_days: int
    updated_at: str | None


class SaveFineRuleRequest(BaseModel):
    item_type: str
    daily_rate: float
    cap: float | None = None


class FineRuleView(BaseModel):
    item_type: ItemType
    daily_rate: float
    cap: float
    updated_at: str | None
