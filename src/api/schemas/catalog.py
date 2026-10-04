"""图书编目相关请求/响应 DTO（Pydantic v2）。

依据：specs/14-api-spec.md §2.3 / §2.9 / §2.10。
项目约定（T-06）：请求 DTO 枚举字段用 str，由应用服务层转换为领域枚举；
响应 DTO 枚举字段直接使用领域枚举。
TitleView 不含 status 字段（采用方案 A：BookTitle 领域实体无 status 字段，
05-domain-model.md §3.5 仅 id/title/authors/isbn/publisher/category_code/
item_type/items/reservations/deleted）。
"""

from __future__ import annotations

from pydantic import BaseModel

from src.domain.common.enums import ItemStatus, ItemType


class CreateTitleRequest(BaseModel):
    title: str
    authors: str | None = None
    isbn: str | None = None
    publisher: str | None = None
    category_code: str | None = None
    item_type: str


class TitleView(BaseModel):
    title_id: int
    title: str
    authors: str | None
    isbn: str | None
    publisher: str | None
    category_code: str | None
    item_type: ItemType


class AddItemRequest(BaseModel):
    barcode: str
    location: str
    item_type: str
    language: str | None = None
    edition: str | None = None
    issue_no: str | None = None
    advisor: str | None = None
    awarding_unit: str | None = None
    degree: str | None = None


class ItemView(BaseModel):
    item_id: int
    barcode: str
    status: ItemStatus
    title_id: int


class TitleSearchResult(BaseModel):
    title_id: int
    title: str
    authors: str | None
    isbn: str | None
    publisher: str | None
    category_code: str | None
    item_type: ItemType
    available_count: int


class TitleListView(BaseModel):
    total: int
    items: list[TitleSearchResult]
