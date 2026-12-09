"""借阅证 Controller（UC-002 + T14 列表/状态变更/补办/注销）。

依据：`docs/api/T10-接口契约-v1.md` §5.2；`docs/team/D-D1-接口适配层草案.md` §3（cards）。
权限：全部接口仅 SYSTEM_ADMIN（Controller 快速失败 + 应用服务层独立校验）。
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_session, require_role
from src.api.schemas.card import CardItem, IssueCardRequest, UpdateCardStatusRequest
from src.api.schemas.common import Page, PageQuery, page_params
from src.application.card_service import CardService
from src.domain.common.enums import Role
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/cards", tags=["借阅证"])


@router.get(
    "",
    response_model=Page[CardItem],
    summary="借阅证列表",
    description="按证号/学号/姓名关键字与状态分页查询；返回含读者信息的条目。",
)
def list_cards(
    keyword: Optional[str] = Query(None, description="证号/学号/姓名模糊匹配"),
    status: Optional[str] = Query(
        None, description="借阅证状态：ACTIVE / LOST / FROZEN / CANCELLED"
    ),
    reader_no: Optional[str] = Query(None, description="按学号精确筛选"),
    page_query: PageQuery = Depends(page_params),
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Page[CardItem]:
    service = CardService(session, clock)
    rows, total = service.search(
        operator[1],
        keyword=keyword,
        status=status,
        reader_no=reader_no,
        page=page_query.page,
        size=page_query.size,
    )
    return Page[CardItem].build([CardItem(**row) for row in rows], total, page_query)


@router.post(
    "",
    status_code=201,
    response_model=CardItem,
    summary="办理借阅证",
    description="仅系统管理员。一名读者至多持有一张有效借阅证；已有有效证返回 409 ACTIVE_CARD_EXISTS。",
)
def issue_card(
    payload: IssueCardRequest,
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> CardItem:
    service = CardService(session, clock)
    row = service.issue_card(operator[0], operator[1], payload.reader_id)
    return CardItem(**row)


@router.patch(
    "/{card_id}",
    response_model=CardItem,
    summary="变更借阅证状态",
    description=(
        "挂失/冻结/恢复：ACTIVE→LOST/FROZEN、LOST/FROZEN→ACTIVE。"
        "CANCELLED 为终态，只能通过 DELETE 注销，传 CANCELLED 返回 400。"
    ),
)
def update_card_status(
    card_id: int,
    payload: UpdateCardStatusRequest,
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> CardItem:
    service = CardService(session, clock)
    return CardItem(**service.update_status(operator[1], card_id, payload.status))


@router.post(
    "/{card_id}/reissue",
    status_code=201,
    response_model=CardItem,
    summary="补办借阅证",
    description="旧证置 CANCELLED，同一事务内生成新证（证号冲突时自动加 -N 后缀）。",
)
def reissue_card(
    card_id: int,
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> CardItem:
    service = CardService(session, clock)
    return CardItem(**service.reissue(operator[1], card_id))


@router.delete(
    "/{card_id}",
    status_code=204,
    response_model=None,
    summary="注销借阅证",
    description="置 status=CANCELLED（保留 deleted=0，注销后读者可重办）。已注销卡片再注销返回 400。",
)
def cancel_card(
    card_id: int,
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Response:
    service = CardService(session, clock)
    service.cancel(operator[1], card_id)
    return Response(status_code=204)
