"""管理员账号相关 DTO（T19）。

依据：`docs/api/T10-接口契约-v1.md` §5.8；`docs/team/D-D1-接口适配层草案.md` §2（AdminItem）。
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from src.domain.common.enums import Role


class AddAdminRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {"staff_no": "L0001", "name": "李四", "password": "lib12345"}
        }
    )

    staff_no: str = Field(..., description="工号（唯一）", examples=["L0001"])
    name: str = Field(..., description="姓名", examples=["李四"])
    password: str = Field(
        ..., min_length=6, max_length=128, description="登录口令（≥6 位，bcrypt 入库）"
    )
    role: Optional[str] = Field(
        "LIBRARIAN", description="角色；当前接口仅支持 LIBRARIAN", examples=["LIBRARIAN"]
    )


class AdminItem(BaseModel):
    admin_id: int
    staff_no: str
    name: str
    role: Role
    created_at: Optional[str]
    deleted: int
