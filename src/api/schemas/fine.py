"""罚款相关请求/响应 DTO（Pydantic v2）。

依据：`docs/api/T10-接口契约-v1.md` §5.6；`docs/team/D-D1-接口适配层草案.md` §2
（FineItem / FineSummary）。

金额以「元」返回，两位小数；`paid_at` 为缴纳时间（ISO 日期时间）。
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from src.domain.common.enums import FineStatus, ItemType


class FineItem(BaseModel):
    fine_id: int
    loan_id: int
    reader_id: int
    reader_no: str
    reader_name: str
    item_barcode: Optional[str]
    title: Optional[str]
    item_type: ItemType
    overdue_days: int
    daily_rate: float
    amount: float
    status: FineStatus
    created_at: Optional[str]
    paid_at: Optional[str]


class FineSummary(BaseModel):
    month: str = Field(..., description="统计月份 YYYY-MM")
    unpaid_count: int
    unpaid_amount: float
    paid_this_month_count: int
    paid_this_month_amount: float
    generated_at: str


class CalculateFineRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"loan_id": 1}})

    loan_id: int = Field(..., description="借阅记录 ID", examples=[1])
