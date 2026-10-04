"""借阅证相关请求/响应 DTO（Pydantic v2）。

依据：specs/14-api-spec.md §2.2（办理借阅证）。
"""

from __future__ import annotations

from pydantic import BaseModel

from src.domain.common.enums import CardStatus


class IssueCardRequest(BaseModel):
    reader_id: int


class CardView(BaseModel):
    card_no: str
    status: CardStatus
    issued_at: str
