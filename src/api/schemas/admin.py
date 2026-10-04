"""管理员操作请求/响应 DTO（Pydantic v2）。

依据：specs/14-api-spec.md §2.2（添加管理员）。
"""

from __future__ import annotations

from pydantic import BaseModel

from src.domain.common.enums import Role


class AddLibrarianRequest(BaseModel):
    staff_no: str
    name: str


class LibrarianView(BaseModel):
    librarian_id: int
    staff_no: str
    name: str
    role: Role
