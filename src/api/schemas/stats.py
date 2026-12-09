"""统计接口 DTO（T20）。

依据：`docs/api/T10-接口契约-v1.md` §5.9；`docs/team/D-D1-接口适配层草案.md` §2。
金额以「元」返回。
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from src.domain.common.enums import ItemType


class StatsOverview(BaseModel):
    reader_count: int
    title_count: int
    item_count: int
    available_item_count: int
    active_loans: int
    today_borrowed: int
    today_returned: int
    overdue_loans: int
    unpaid_fines: int
    unpaid_amount: float
    waiting_reservations: int
    ready_reservations: int
    generated_at: str


class TrendPoint(BaseModel):
    date: str
    borrowed: int
    returned: int


class TopBook(BaseModel):
    title_id: int
    title: str
    authors: Optional[str]
    item_type: ItemType
    borrow_count: int


class CategoryStat(BaseModel):
    item_type: ItemType
    borrow_count: int


class OverdueRow(BaseModel):
    loan_id: int
    reader_id: int
    reader_no: str
    reader_name: str
    item_barcode: str
    title: str
    due_date: str
    overdue_days: int
    estimated_fine: float = Field(0.0, description="预估罚款（元），当前为占位 0")
