"""读者相关请求/响应 DTO（Pydantic v2）。

依据：specs/14-api-spec.md §2.1（注册读者）。
项目约定（见 schemas/__init__.py）：请求 DTO 枚举字段使用 str，由应用服务层转换；
响应 DTO 枚举字段直接使用领域枚举。
"""

from __future__ import annotations

from pydantic import BaseModel

from src.domain.common.enums import ReaderCategory


class RegisterReaderRequest(BaseModel):
    name: str
    reader_category: str
    reader_no: str
    contact: str | None = None


class ReaderView(BaseModel):
    reader_id: int
    reader_no: str
    name: str
    reader_category: ReaderCategory
    contact: str | None
    registered_at: str
