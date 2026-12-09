"""借阅证相关请求/响应 DTO（Pydantic v2）。

依据：`docs/api/T10-接口契约-v1.md` §5.2；`docs/team/D-D1-接口适配层草案.md` §2（CardItem）。
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from src.domain.common.enums import CardStatus


class IssueCardRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"reader_id": 1}})

    reader_id: int = Field(..., description="读者 ID", examples=[1])


class UpdateCardStatusRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"status": "LOST"}})

    status: str = Field(
        ...,
        description=(
            "目标状态：ACTIVE（恢复）/ LOST（挂失）/ FROZEN（冻结）；"
            "CANCELLED 请用 DELETE /cards/{card_id}"
        ),
        examples=["LOST"],
    )


class CardItem(BaseModel):
    """借阅证条目（含读者信息，供管理页与详情抽屉直接渲染）。"""

    card_id: int
    card_no: str
    reader_id: int
    reader_no: str
    reader_name: str
    status: CardStatus
    issued_at: str
    updated_at: str
