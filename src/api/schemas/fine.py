"""罚款查询请求/响应 DTO（Pydantic v2）。

依据：specs/14-api-spec.md §2.6（罚款查询）。响应 DTO 枚举字段直接使用领域枚举
（ItemType / FineStatus），请求仅含 reader_id 查询参数（见 fine router）。
"""

from __future__ import annotations

from pydantic import BaseModel

from src.domain.common.enums import FineStatus, ItemType


class FineView(BaseModel):
    fine_id: int
    loan_id: int
    item_type: ItemType
    overdue_days: int
    daily_rate: float
    amount: float
    status: FineStatus


class FineListView(BaseModel):
    items: list[FineView]


class CalculateFineRequest(BaseModel):
    loan_id: int


class CalculateFineResponse(BaseModel):
    fine_id: int
    loan_id: int
    item_type: ItemType
    overdue_days: int
    daily_rate: float
    amount: float
    status: FineStatus
