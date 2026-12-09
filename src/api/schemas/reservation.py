"""预约相关请求/响应 DTO（Pydantic v2）。

依据：`docs/api/T10-接口契约-v1.md` §5.5；`docs/team/D-D1-接口适配层草案.md` §2（ReservationItem）。
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from src.domain.common.enums import ItemType, ReservationStatus


class ReserveRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"title_id": 1, "reader_id": 2}})

    title_id: int = Field(..., description="图书标题 ID", examples=[1])
    reader_id: Optional[int] = Field(
        None,
        description="读者 ID；读者本人可省略，馆员/管理员必须指定",
        examples=[2],
    )


class ReservationItem(BaseModel):
    reservation_id: int
    reader_id: int
    reader_no: str
    reader_name: str
    title_id: int
    title: str
    authors: Optional[str]
    item_type: ItemType
    queue_position: Optional[int] = Field(None, description="FIFO 名次（1 起）；非有效预约为 null")
    status: ReservationStatus
    created_at: str
    ready_at: Optional[str]
    expire_at: Optional[str]


class ReleaseExpiredResult(BaseModel):
    released: int = Field(..., description="本次被取消（超时未取）的预约数")
