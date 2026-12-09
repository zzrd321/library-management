"""认证相关请求/响应 DTO（T11）。

依据：团队任务文档 T11；`docs/api/T10-接口契约-v1.md` §2。

- ``LoginView``：`{token, role, id, name}`（契约冻结字段名）；
- ``MeView``：读者登录时带 `reader_id/reader_no/reader_category/card_no/card_status`，
  馆员/管理员带 `staff_no`，供前端 `/me` 页与首屏菜单使用。
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from src.domain.common.enums import Role


class LoginRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {"account": "lib01", "password": "lib123"}}
    )

    account: str = Field(
        ..., min_length=1, max_length=32, description="账号：证号 / 工号", examples=["lib01"]
    )
    password: str = Field(
        ..., min_length=1, max_length=128, description="口令", examples=["lib123"]
    )


class LoginView(BaseModel):
    token: str = Field(..., description="JWT（HS256，8 小时）")
    role: Role = Field(..., description="角色：READER / LIBRARIAN / SYSTEM_ADMIN")
    id: int = Field(..., description="账号 id（读者 id / 馆员 id / 管理员 id）")
    name: str = Field(..., description="姓名")


class MeView(BaseModel):
    id: int
    role: Role
    name: str
    account: str
    staff_no: Optional[str] = None
    reader_id: Optional[int] = None
    reader_no: Optional[str] = None
    reader_category: Optional[str] = None
    card_no: Optional[str] = None
    card_status: Optional[str] = None
    extra: dict = Field(default_factory=dict)
