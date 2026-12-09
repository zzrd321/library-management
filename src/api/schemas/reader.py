"""读者相关请求/响应 DTO（Pydantic v2）。

依据：`docs/api/T10-接口契约-v1.md` §5.1；`docs/team/D-D1-接口适配层草案.md` §2
（ReaderListItem / ReaderDetail / ReaderWorkbenchCard / ReaderPayload）。

- 响应 DTO 枚举字段直接使用领域枚举；
- 金额以「元」返回（float）；日期为 ISO 字符串（YYYY-MM-DD）；
- `deleted` 以 0/1 返回，便于前端统一判断逻辑删除。
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from src.domain.common.enums import CardStatus, ReaderCategory


class RegisterReaderRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "张三",
                "reader_category": "UNDERGRADUATE",
                "reader_no": "20260001",
                "contact": "zhangsan@example.edu",
                "grade": "2024级",
            }
        }
    )

    name: str = Field(..., description="读者姓名", examples=["张三"])
    reader_category: str = Field(
        ...,
        description=(
            "读者类别，取值：JUNIOR_COLLEGE / UNDERGRADUATE / POSTGRADUATE / "
            "DOCTORAL / TEACHER"
        ),
        examples=["UNDERGRADUATE"],
    )
    reader_no: str = Field(
        ..., description="学号或工号（业务唯一键）", examples=["20260001"]
    )
    contact: str | None = Field(
        None, description="联系方式（可选）", examples=["zhangsan@example.edu"]
    )
    grade: str | None = Field(None, description="年级（学生类读者）", examples=["2024级"])
    department: str | None = Field(None, description="院系（教师类读者）", examples=["计算机学院"])


class UpdateReaderRequest(BaseModel):
    """编辑读者资料；`reader_no` 不可修改，未提供的字段保持不变。"""

    model_config = ConfigDict(
        json_schema_extra={"example": {"name": "张三", "contact": "13900001111"}}
    )

    name: str | None = Field(None, description="姓名", examples=["张三"])
    contact: str | None = Field(None, description="联系方式", examples=["13900001111"])
    grade: str | None = Field(None, description="年级（学生类）", examples=["2024级"])
    department: str | None = Field(None, description="院系（教师类）", examples=["计算机学院"])


class ReaderView(BaseModel):
    """注册读者的最小返回（保留向后兼容）。"""

    reader_id: int
    reader_no: str
    name: str
    reader_category: ReaderCategory
    contact: str | None
    registered_at: str


class ReaderListItem(BaseModel):
    """读者列表项（契约冻结字段，含借阅证/在借/欠费/预约聚合）。"""

    reader_id: int
    reader_no: str
    name: str
    reader_category: ReaderCategory
    contact: str | None
    grade: str | None
    department: str | None
    registered_at: str
    deleted: int
    card_no: str | None
    card_status: CardStatus | None
    active_count: int
    max_books: int
    overdue_count: int
    max_overdue_days: int
    unpaid_amount: float
    active_reservations: int


class CardBrief(BaseModel):
    card_no: str
    status: CardStatus
    issued_at: str


class ActiveLoanView(BaseModel):
    loan_id: int
    item_barcode: str
    title: str
    borrowed_at: str
    due_date: str


class ReaderDetail(ReaderListItem):
    loan_days: int
    card: CardBrief | None
    active_loans: list[ActiveLoanView]


class ReaderWorkbenchCard(BaseModel):
    """借还工作台读者卡（按证号一次性取齐额度/在借/逾期/欠费/预约）。"""

    reader_id: int
    reader_no: str
    name: str
    reader_category: ReaderCategory
    card_no: str
    card_status: CardStatus
    max_books: int
    loan_days: int
    active_count: int
    overdue_count: int
    max_overdue_days: int
    active_reservations: int
    unpaid_amount: float
    has_overdue: bool = Field(False, description="是否存在逾期在借（前端红色告警用）")
