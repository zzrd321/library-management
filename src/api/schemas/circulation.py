"""借阅流通相关请求/响应 DTO（Pydantic v2）。

依据：`docs/api/T10-接口契约-v1.md` §5.4；`docs/team/D-D1-接口适配层草案.md` §2
（LoanItem / BorrowResult / ReturnResult）。

- 借书入参 `reader_id` 与 `card_no` **二选一**（工作台直接扫证号，省一次查询）；
- 金额以「元」返回；日期 ISO 字符串；
- `status` 由 `returned_at` 派生（ACTIVE / RETURNED），便于前端统一渲染。
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from src.domain.common.enums import FineStatus


class BorrowRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {"card_no": "CARD2026000001", "barcode": "B0001"}}
    )

    reader_id: Optional[int] = Field(
        None, description="被代理读者 ID（与 card_no 二选一）", examples=[1]
    )
    card_no: Optional[str] = Field(
        None, description="借阅证号（与 reader_id 二选一，工作台用）", examples=["CARD2026000001"]
    )
    barcode: str = Field(..., description="副本条码", examples=["B0001"])


class BorrowResult(BaseModel):
    loan_id: int
    item_barcode: str
    title: str
    borrowed_at: str
    due_date: str
    operator_id: int


class ReturnRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"reader_id": 1}})

    reader_id: int = Field(
        ..., description="借阅人 ID（须与该借阅记录一致）", examples=[1]
    )


class ReturnResult(BaseModel):
    loan_id: int
    returned_at: str
    overdue_days: int
    fine_id: Optional[int]
    fine_amount: float
    fine_status: Optional[FineStatus]
    item_disposition: str


class LoanItem(BaseModel):
    """借阅记录（含读者、书目与罚款信息，列表/详情/我的借阅共用）。"""

    loan_id: int
    reader_id: int
    reader_no: str
    reader_name: str
    item_barcode: str
    title: str
    item_type: str
    borrowed_at: str
    due_date: str
    returned_at: Optional[str]
    status: str
    is_overdue: bool
    overdue_days: int
    fine_id: Optional[int]
    fine_amount: float
    fine_status: Optional[FineStatus]
    operator_id: int
