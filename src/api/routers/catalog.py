"""图书编目 Controller（UC-006 / UC-008 / UC-010）。

依据：specs/09-design-model.md §2.1；specs/14-api-spec.md §2.3/§2.9/§2.10。
Controller 仅做 DTO 语法校验 + 类型转换（str→枚举）+ 调用单一应用服务方法
+ 序列化响应。禁止业务规则判定、Repository 直接访问与 SQL（constitution 第 5 条）。

说明：从请求 DTO 的 str 转换为领域枚举属于类型转换（非业务规则判断），
非法值抛领域 ValidationError（经 error_handlers 映射为 400 VALIDATION_FAILED）。
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_operator, get_session, require_role
from src.api.schemas.catalog import (
    AddItemRequest,
    CreateTitleRequest,
    ItemView,
    TitleListView,
    TitleSearchResult,
    TitleView,
)
from src.application.catalog_service import CatalogService
from src.domain.common.enums import ItemType, Language, Role
from src.domain.common.errors import ValidationError
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/titles", tags=["catalog"])


def _parse_item_type(value: str) -> ItemType:
    try:
        return ItemType(value)
    except ValueError:
        raise ValidationError("item_type is not a valid enum value")


def _parse_language(value: Optional[str]) -> Optional[Language]:
    if not value:
        return None
    try:
        return Language(value)
    except ValueError:
        raise ValidationError("language is not a valid enum value")


@router.post("", status_code=201, response_model=TitleView)
def create_title(
    payload: CreateTitleRequest,
    operator: tuple[int, Role] = Depends(require_role(Role.LIBRARIAN, Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> TitleView:
    operator_id, operator_role = operator
    service = CatalogService(session, clock)
    title = service.create_title(
        operator_id=operator_id,
        operator_role=operator_role,
        title=payload.title,
        authors=payload.authors,
        isbn=payload.isbn,
        publisher=payload.publisher,
        category_code=payload.category_code,
        item_type=_parse_item_type(payload.item_type),
    )
    return TitleView(
        title_id=title.id,
        title=title.title,
        authors=title.authors,
        isbn=str(title.isbn),
        publisher=title.publisher,
        category_code=title.category_code,
        item_type=title.item_type,
    )


@router.post("/{title_id}/items", status_code=201, response_model=ItemView)
def add_item(
    title_id: int,
    payload: AddItemRequest,
    operator: tuple[int, Role] = Depends(require_role(Role.LIBRARIAN, Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ItemView:
    operator_id, operator_role = operator
    service = CatalogService(session, clock)
    item = service.add_item(
        operator_id=operator_id,
        operator_role=operator_role,
        title_id=title_id,
        barcode=payload.barcode,
        location=payload.location,
        item_type=_parse_item_type(payload.item_type),
        language=_parse_language(payload.language),
        edition=payload.edition,
        issue_no=payload.issue_no,
        advisor=payload.advisor,
        awarding_unit=payload.awarding_unit,
        degree=payload.degree,
    )
    return ItemView(
        item_id=item.id,
        barcode=str(item.barcode),
        status=item.status,
        title_id=item.title_id,
    )


@router.get("", response_model=TitleListView)
def search_titles(
    keyword: Optional[str] = Query(None),
    isbn: Optional[str] = Query(None),
    category_code: Optional[str] = Query(None),
    item_type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1),
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> TitleListView:
    operator_id, operator_role = operator
    service = CatalogService(session, clock)
    results = service.search_titles(
        operator_id=operator_id,
        operator_role=operator_role,
        keyword=keyword,
        isbn=isbn,
        category_code=category_code,
        item_type=_parse_item_type(item_type) if item_type else None,
        page=page,
        size=size,
    )
    return TitleListView(
        total=len(results),
        items=[
            TitleSearchResult(
                title_id=t.id,
                title=t.title,
                authors=t.authors,
                isbn=str(t.isbn),
                publisher=t.publisher,
                category_code=t.category_code,
                item_type=t.item_type,
                available_count=cnt,
            )
            for t, cnt in results
        ],
    )
