"""图书编目相关请求/响应 DTO（Pydantic v2）。

依据：`docs/api/T10-接口契约-v1.md` §5.3；`docs/team/D-D1-接口适配层草案.md` §2
（TitleItem / ItemDetail / TitlePayload / ItemPayload）。

- `TitleItem` 同时用于列表与详情，含 `item_count`（在藏）与 `available_count`（可借）；
- `ItemDetail` 含书名/作者，工作台按条码查询可直接用；
- `item_type` 只在新增时确定，编辑接口不接受该字段。
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from src.domain.common.enums import ItemStatus, ItemType


class CreateTitleRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "软件工程",
                "authors": "张三",
                "isbn": "9787111558422",
                "publisher": "机械工业出版社",
                "category_code": "TP311",
                "item_type": "CHINESE_BOOK",
            }
        }
    )

    title: str = Field(..., description="书名/题名", examples=["软件工程"])
    authors: str | None = Field(
        None, description="作者（多作者可用逗号分隔）", examples=["张三"]
    )
    isbn: str | None = Field(
        None, description="ISBN（可空）", examples=["9787111558422"]
    )
    publisher: str | None = Field(
        None, description="出版社", examples=["机械工业出版社"]
    )
    category_code: str | None = Field(
        None, description="中图分类号", examples=["TP311"]
    )
    item_type: str = Field(
        ...,
        description=(
            "借出物类型：CHINESE_BOOK / FOREIGN_BOOK / CHINESE_MAGAZINE / "
            "FOREIGN_MAGAZINE / THESIS"
        ),
        examples=["CHINESE_BOOK"],
    )


class UpdateTitleRequest(BaseModel):
    """编辑书目；`item_type` 不可修改（决定罚款规则取值）。"""

    model_config = ConfigDict(
        json_schema_extra={"example": {"publisher": "人民邮电出版社"}}
    )

    title: str | None = Field(None, description="书名/题名")
    authors: str | None = Field(None, description="作者")
    isbn: str | None = Field(None, description="ISBN")
    publisher: str | None = Field(None, description="出版社")
    category_code: str | None = Field(None, description="中图分类号")


class TitleItem(BaseModel):
    title_id: int
    title: str
    authors: str | None
    isbn: str | None
    publisher: str | None
    category_code: str | None
    item_type: ItemType
    item_count: int
    available_count: int


class AddItemRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "barcode": "B0001",
                "location": "A-01-01",
                "item_type": "CHINESE_BOOK",
                "language": "CHINESE",
                "edition": "第2版",
            }
        }
    )

    barcode: str = Field(..., description="条码（全局唯一）", examples=["B0001"])
    location: str = Field(..., description="馆藏位置", examples=["A-01-01"])
    item_type: str = Field(
        ..., description="借出物类型（应与标题一致）", examples=["CHINESE_BOOK"]
    )
    language: str | None = Field(
        None, description="语言：CHINESE / FOREIGN（可空）", examples=["CHINESE"]
    )
    edition: str | None = Field(None, description="版次（图书类）", examples=["第2版"])
    issue_no: str | None = Field(None, description="期号（期刊类）", examples=["2026-10"])
    advisor: str | None = Field(None, description="导师（论文类）")
    awarding_unit: str | None = Field(None, description="授予单位（论文类）")
    degree: str | None = Field(None, description="学位（论文类）")


class ItemDetail(BaseModel):
    item_id: int
    barcode: str
    status: ItemStatus
    title_id: int
    title: str
    authors: str | None
    item_type: ItemType
    location: str | None
    language: str | None
    edition: str | None
    issue_no: str | None
    advisor: str | None
    awarding_unit: str | None
    degree: str | None
    deleted: int
