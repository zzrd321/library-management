"""借阅流通相关请求/响应 DTO（Pydantic v2）。

依据：specs/14-api-spec.md §2.4（办理借书）。
LoanView.item_barcode 直接取自请求体的 barcode（即被借副本），
避免 Controller 直接访问 Repository（constitution 第 5 条）。
"""

from __future__ import annotations

from pydantic import BaseModel

from src.domain.common.enums import FineStatus


class BorrowRequest(BaseModel):
    reader_id: int
    barcode: str


class LoanView(BaseModel):
    loan_id: int
    item_barcode: str
    due_date: str
    operator_id: int


class ReturnRequest(BaseModel):
    reader_id: int


class ReturnView(BaseModel):
    returned_at: str
    overdue_days: int
    fine_amount: float
    fine_status: FineStatus | None
    item_disposition: str


class LoanSummaryView(BaseModel):
    """借阅查询响应（UC-013，14-api-spec §2.7）。

    与借书响应 LoanView（§2.4）字段集正交：operator_id 只在借书响应，
    borrowed_at/returned_at/is_overdue/fine_* 只在查询响应（偏离②，选乙）。
    """

    loan_id: int
    item_barcode: str
    borrowed_at: str
    due_date: str
    returned_at: str | None
    is_overdue: bool
    fine_amount: float
    fine_status: FineStatus | None


class LoanListView(BaseModel):
    items: list[LoanSummaryView]
