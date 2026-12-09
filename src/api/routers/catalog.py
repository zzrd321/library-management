"""图书编目 Controller（UC-006 / UC-008 / UC-010 + T15 详情/编辑/删除/副本列表）。

依据：`docs/api/T10-接口契约-v1.md` §5.3；`docs/team/D-D1-接口适配层草案.md` §3（catalog）。
Controller 仅做 DTO 语法校验 + str→枚举转换 + 调用单一应用服务方法 + 序列化。
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Path, Query, Response
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_operator, get_session, require_role
from src.api.schemas.catalog import (
    AddItemRequest,
    CreateTitleRequest,
    ItemDetail,
    TitleItem,
    UpdateTitleRequest,
)
from src.api.schemas.common import Page, PageQuery, page_params
from src.application.catalog_service import CatalogService
from src.domain.common.enums import ItemType, Language, Role
from src.domain.common.errors import ValidationError
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/titles", tags=["图书编目与检索"])

_MANAGERS = (Role.LIBRARIAN, Role.SYSTEM_ADMIN)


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


@router.post(
    "",
    status_code=201,
    response_model=TitleItem,
    summary="新增图书标题",
    description=(
        "馆员或管理员编目。item_type 决定罚款规则取值："
        "CHINESE_BOOK / FOREIGN_BOOK / CHINESE_MAGAZINE / FOREIGN_MAGAZINE / THESIS。"
    ),
)
def create_title(
    payload: CreateTitleRequest,
    operator: tuple[int, Role] = Depends(require_role(*_MANAGERS)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> TitleItem:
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
    return TitleItem(**service.get_title(operator_role, title.id))


@router.get(
    "",
    response_model=Page[TitleItem],
    summary="查询图书",
    description=(
        "按书名/作者模糊关键字、ISBN 精确值、中图分类号、借出物类型检索；"
        "返回统一分页结构 {items,total,page,size}，"
        "每个标题附在藏数（item_count）与可借数（available_count）。"
    ),
)
def search_titles(
    keyword: Optional[str] = Query(None, description="书名或作者关键字（模糊匹配）"),
    isbn: Optional[str] = Query(None, description="ISBN（精确匹配）"),
    category_code: Optional[str] = Query(None, description="中图分类号"),
    item_type: Optional[str] = Query(
        None, description="借出物类型（CHINESE_BOOK / FOREIGN_BOOK / …）"
    ),
    page_query: PageQuery = Depends(page_params),
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Page[TitleItem]:
    operator_id, operator_role = operator
    service = CatalogService(session, clock)
    parsed_item_type = _parse_item_type(item_type) if item_type else None
    rows = service.search_titles(
        operator_id=operator_id,
        operator_role=operator_role,
        keyword=keyword,
        isbn=isbn,
        category_code=category_code,
        item_type=parsed_item_type,
        page=page_query.page,
        size=page_query.size,
    )
    total = service.count_titles(
        operator_id=operator_id,
        operator_role=operator_role,
        keyword=keyword,
        isbn=isbn,
        category_code=category_code,
        item_type=parsed_item_type,
    )
    return Page[TitleItem].build([TitleItem(**row) for row in rows], total, page_query)


@router.post(
    "/{title_id}/items",
    status_code=201,
    response_model=ItemDetail,
    summary="新增馆藏副本",
    description="条码全局唯一，新副本初始状态为 AVAILABLE；返回含书名/作者的副本详情。",
)
def add_item(
    payload: AddItemRequest,
    title_id: int = Path(..., description="所属图书标题 ID"),
    operator: tuple[int, Role] = Depends(require_role(*_MANAGERS)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ItemDetail:
    operator_id, operator_role = operator
    service = CatalogService(session, clock)
    row = service.add_item(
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
    return ItemDetail(**row)


@router.get(
    "/{title_id}/items",
    response_model=Page[ItemDetail],
    summary="副本列表",
    description="按状态筛选某标题下的在藏副本（逻辑删除的不返回）。",
)
def list_items(
    title_id: int = Path(..., description="所属图书标题 ID"),
    status: Optional[str] = Query(
        None, description="副本状态：AVAILABLE / BORROWED / RESERVED / UNAVAILABLE"
    ),
    page_query: PageQuery = Depends(page_params),
    operator: tuple[int, Role] = Depends(require_role(*_MANAGERS)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Page[ItemDetail]:
    service = CatalogService(session, clock)
    rows, total = service.list_items(
        operator[1],
        title_id,
        status=status,
        page=page_query.page,
        size=page_query.size,
    )
    return Page[ItemDetail].build([ItemDetail(**row) for row in rows], total, page_query)


@router.get(
    "/{title_id}",
    response_model=TitleItem,
    summary="标题详情",
    description="返回书目信息与在藏/可借副本数。",
)
def get_title(
    title_id: int,
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> TitleItem:
    service = CatalogService(session, clock)
    return TitleItem(**service.get_title(operator[1], title_id))


@router.put(
    "/{title_id}",
    response_model=TitleItem,
    summary="编辑标题",
    description="修改 book 书目信息；item_type 不可修改。",
)
def update_title(
    title_id: int,
    payload: UpdateTitleRequest,
    operator: tuple[int, Role] = Depends(require_role(*_MANAGERS)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> TitleItem:
    service = CatalogService(session, clock)
    changes = payload.model_dump(exclude_unset=True)
    return TitleItem(**service.update_title(operator[1], title_id, changes))


@router.delete(
    "/{title_id}",
    status_code=204,
    response_model=None,
    summary="删除标题（逻辑删除）",
    description="仍有在藏副本时返回 409 FK_CONSTRAINT；请先剔旧副本。",
)
def delete_title(
    title_id: int,
    operator: tuple[int, Role] = Depends(require_role(*_MANAGERS)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Response:
    service = CatalogService(session, clock)
    service.delete_title(operator[1], title_id)
    return Response(status_code=204)
