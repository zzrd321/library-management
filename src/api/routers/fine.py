"""罚款 Controller（FR-015 + T18 全量查询/缴纳/汇总）。

依据：`docs/api/T10-接口契约-v1.md` §5.6；`docs/team/D-D1-接口适配层草案.md` §3（fines）。
权限：查询/汇总/缴纳为馆员或管理员；`/me` 仅读者。
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_operator, get_session, require_role
from src.api.schemas.common import Page, PageQuery, page_params
from src.api.schemas.fine import (
    CalculateFineRequest,
    FineItem,
    FineSummary,
)
from src.application.fine_service import FineService
from src.domain.common.enums import Role
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/fines", tags=["罚款"])

_MANAGERS = (Role.LIBRARIAN, Role.SYSTEM_ADMIN)


@router.get(
    "",
    response_model=Page[FineItem],
    summary="罚款全量查询",
    description=(
        "馆员/管理员可查全馆（不传 reader_id 也行），支持读者、证号、状态、关键字、"
        "产生日期区间筛选；读者身份强制只查本人。"
    ),
)
def list_fines(
    reader_id: Optional[int] = Query(None, description="读者 ID"),
    card_no: Optional[str] = Query(None, description="借阅证号"),
    status: Optional[str] = Query(None, description="UNPAID / PAID"),
    keyword: Optional[str] = Query(None, description="读者姓名/学号/书名模糊匹配"),
    date_from: Optional[date] = Query(None, description="产生日期起（含）"),
    date_to: Optional[date] = Query(None, description="产生日期止（含）"),
    page_query: PageQuery = Depends(page_params),
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Page[FineItem]:
    operator_id, operator_role = operator
    service = FineService(session, clock)
    rows, total = service.search(
        operator_id,
        operator_role,
        reader_id=reader_id,
        card_no=card_no,
        status=status,
        keyword=keyword,
        date_from=date_from,
        date_to=date_to,
        page=page_query.page,
        size=page_query.size,
    )
    return Page[FineItem].build([FineItem(**row) for row in rows], total, page_query)


@router.get(
    "/me",
    response_model=Page[FineItem],
    summary="我的罚款",
    description="读者查询本人的罚款记录。",
)
def list_my_fines(
    status: Optional[str] = Query(None, description="UNPAID / PAID"),
    page_query: PageQuery = Depends(page_params),
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Page[FineItem]:
    operator_id, operator_role = operator
    service = FineService(session, clock)
    rows, total = service.my_fines(
        operator_id,
        operator_role,
        status=status,
        page=page_query.page,
        size=page_query.size,
    )
    return Page[FineItem].build([FineItem(**row) for row in rows], total, page_query)


@router.get(
    "/summary",
    response_model=FineSummary,
    summary="罚款汇总",
    description="未缴笔数/金额 + 本月已缴笔数/金额，供罚款页汇总条与仪表盘使用。",
)
def get_fine_summary(
    operator: tuple[int, Role] = Depends(require_role(*_MANAGERS)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> FineSummary:
    service = FineService(session, clock)
    return FineSummary(**service.summary(operator[1]))


@router.post(
    "/calculate",
    status_code=200,
    response_model=None,
    summary="结算超期罚款",
    description="按借阅记录计算逾期天数与罚款（单价 × 天数，受封顶限制）；未超期返回 204。",
)
def calculate_fine(
    payload: CalculateFineRequest,
    operator: tuple[int, Role] = Depends(require_role(*_MANAGERS)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> "Response | FineItem":
    operator_id, operator_role = operator
    service = FineService(session, clock)
    result = service.calculate(operator_id, operator_role, payload.loan_id)
    if result is None:
        return Response(status_code=204)
    return FineItem(**service.get_by_id(operator_role, result.id))


@router.post(
    "/{fine_id}/pay",
    response_model=FineItem,
    summary="缴纳罚款",
    description="UNPAID → PAID 并写入 paid_at；已缴再缴返回 409（details.reason=ALREADY_PAID）。",
)
def pay_fine(
    fine_id: int,
    operator: tuple[int, Role] = Depends(require_role(*_MANAGERS)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> FineItem:
    service = FineService(session, clock)
    return FineItem(**service.pay(operator[1], fine_id))
