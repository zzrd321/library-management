"""通用请求/响应 DTO：统一分页（T10 接口契约冻结项）。

依据：团队任务文档 T10「统一分页 ``{items,total,page,size}``」；
specs/14-api-spec.md §1.1（基础路径 `/api/v1`）、§1.4（数据约定）。

契约约束（冻结后变更须提前 1 天通知 C/D/E）：
- 所有列表查询一律使用 ``PageQuery``（page 从 1 开始，size 默认 20、上限 100）；
- 所有列表响应一律为 ``Page[T]``，字段名固定为 ``items / total / page / size``；
- ``total`` 是「满足条件的总条数」，不是当前页条数；空结果返回 200 + ``items=[]`` + ``total=0``。
"""

from __future__ import annotations

from typing import Generic, Sequence, TypeVar

from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")

DEFAULT_PAGE = 1
DEFAULT_SIZE = 20
MAX_SIZE = 100


class PageQuery(BaseModel):
    """分页查询参数（应用服务层与 Controller 之间传递的唯一分页载体）。"""

    page: int = Field(DEFAULT_PAGE, ge=1, description="页码，从 1 开始")
    size: int = Field(
        DEFAULT_SIZE, ge=1, le=MAX_SIZE, description="每页条数，默认 20，上限 100"
    )

    @property
    def offset(self) -> int:
        """SQL OFFSET = (page - 1) * size。"""
        return (self.page - 1) * self.size


def page_params(
    page: int = Query(DEFAULT_PAGE, ge=1, description="页码，从 1 开始"),
    size: int = Query(
        DEFAULT_SIZE, ge=1, le=MAX_SIZE, description="每页条数，默认 20，上限 100"
    ),
) -> PageQuery:
    """FastAPI 依赖：把 ``page`` / ``size`` 查询参数收敛为 ``PageQuery``。"""
    return PageQuery(page=page, size=size)


class Page(BaseModel, Generic[T]):
    """统一分页响应体（所有列表接口共用，禁止各接口自定义字段名）。"""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"items": [], "total": 0, "page": 1, "size": 20}
        }
    )

    items: list[T] = Field(default_factory=list, description="当前页数据")
    total: int = Field(0, ge=0, description="满足条件的总条数（非当前页条数）")
    page: int = Field(DEFAULT_PAGE, ge=1, description="当前页码")
    size: int = Field(DEFAULT_SIZE, ge=1, description="每页条数")

    @classmethod
    def build(cls, items: Sequence[T], total: int, query: PageQuery) -> "Page[T]":
        """由「当前页数据 + 总数 + 分页参数」构造响应，避免各 Controller 自行拼装。"""
        return cls(items=list(items), total=total, page=query.page, size=query.size)
