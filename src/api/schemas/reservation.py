"""预约相关请求/响应 DTO（Pydantic v2）。

依据：specs/14-api-spec.md §2.8（预约图书）。
项目约定（见 schemas/__init__.py）：请求 DTO 枚举字段使用 str，由应用服务层转换；
响应 DTO 枚举字段直接使用领域枚举。
"""

from __future__ import annotations

from pydantic import BaseModel

from src.domain.common.enums import ReservationStatus


class ReserveRequest(BaseModel):
    title_id: int
    # READER 时省略，取自身；管理员必填（见 Controller）
    reader_id: int | None = None


class ReservationView(BaseModel):
    reservation_id: int
    queue_position: int
    status: ReservationStatus
