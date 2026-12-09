"""规则维护请求/响应 DTO（Pydantic v2）。

依据：specs/14-api-spec.md §2.11（维护规则）。金额字段：请求以「元」(float) 收，
响应以「元」(float) 出；分↔元转换在 Controller 层完成（见 policy router）。
请求枚举字段用 str，由 Controller 转领域枚举（项目约定 T-06）。
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from src.domain.common.enums import ItemType, ReaderCategory


class SaveBorrowPolicyRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {"category": "UNDERGRADUATE", "max_books": 5, "loan_days": 30}
        }
    )

    category: str = Field(
        ...,
        description=(
            "读者类别：JUNIOR_COLLEGE / UNDERGRADUATE / POSTGRADUATE / "
            "DOCTORAL / TEACHER"
        ),
        examples=["UNDERGRADUATE"],
    )
    max_books: int = Field(..., description="最大同时借阅册数", examples=[5])
    loan_days: int = Field(..., description="借阅天数", examples=[30])


class BorrowPolicyView(BaseModel):
    category: ReaderCategory
    max_books: int
    loan_days: int
    updated_at: str | None


class SaveFineRuleRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {"item_type": "CHINESE_BOOK", "daily_rate": 0.2, "cap": 50.0}
        }
    )

    item_type: str = Field(
        ...,
        description=(
            "借出物类型：CHINESE_BOOK / FOREIGN_BOOK / CHINESE_MAGAZINE / "
            "FOREIGN_MAGAZINE / THESIS"
        ),
        examples=["CHINESE_BOOK"],
    )
    daily_rate: float = Field(..., description="超期日单价（元/天）", examples=[0.2])
    cap: float | None = Field(
        None, description="罚款封顶金额（元），缺省 50.00", examples=[50.0]
    )


class FineRuleView(BaseModel):
    item_type: ItemType
    daily_rate: float
    cap: float
    updated_at: str | None
