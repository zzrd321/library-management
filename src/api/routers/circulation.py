"""借阅流通 Controller（UC-011 借书 / UC-012 还书 / UC-013 查询 + T16 全量借阅与工作台）。

依据：`docs/api/T10-接口契约-v1.md` §5.4；`docs/team/D-D1-接口适配层草案.md` §3（loans）。
Controller 仅做 DTO 校验 + 调用单一应用服务方法 + 序列化；角色与归属判定在应用服务层。
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_operator, get_session, require_role
from src.api.schemas.circulation import (
    BorrowRequest,
    BorrowResult,
    LoanItem,
    ReturnRequest,
    ReturnResult,
)
from src.api.schemas.common import Page, PageQuery, page_params
from src.application.circulation_service import CirculationService
from src.application.errors import PermissionDeniedError
from src.domain.common.enums import Role
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/loans", tags=["借阅流通"])


@router.post(
    "",
    status_code=201,
    response_model=BorrowResult,
    summary="办理借书",
    description=(
        "馆员或系统管理员代理读者借书（读者不能自行发起）。"
        "reader_id 与 card_no 二选一；依次校验借阅证状态、额度、逾期、副本可借，"
        "并以状态条件更新防止并发重复借出。"
    ),
)
def borrow_book(
    payload: BorrowRequest,
    operator: tuple[int, Role] = Depends(require_role(Role.LIBRARIAN, Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> BorrowResult:
    operator_id, operator_role = operator
    service = CirculationService(session, clock)
    loan = service.borrow_book(
        operator_id=operator_id,
        operator_role=operator_role,
        reader_id=payload.reader_id,
        barcode=payload.barcode,
        card_no=payload.card_no,
    )
    row = service.get_loan(operator_id, operator_role, loan.id)
    return BorrowResult(
        loan_id=row["loan_id"],
        item_barcode=row["item_barcode"],
        title=row["title"],
        borrowed_at=row["borrowed_at"],
        due_date=row["due_date"],
        operator_id=row["operator_id"],
    )


@router.post(
    "/{loan_id}/return",
    status_code=200,
    response_model=ReturnResult,
    summary="办理还书",
    description=(
        "记录归还时间；超期则按规则生成罚款；副本归还后若有预约队列，自动分配给队首读者。"
    ),
)
def return_book(
    loan_id: int,
    payload: ReturnRequest,
    operator: tuple[int, Role] = Depends(require_role(Role.LIBRARIAN, Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ReturnResult:
    operator_id, operator_role = operator
    service = CirculationService(session, clock)
    loan, fine_record, allocated, _ = service.return_book(
        operator_id=operator_id,
        operator_role=operator_role,
        reader_id=payload.reader_id,
        loan_id=loan_id,
    )
    return ReturnResult(
        loan_id=loan.id,
        returned_at=loan.returned_at.isoformat(),
        overdue_days=loan.overdue_days(loan.returned_at) if loan.returned_at else 0,
        fine_id=fine_record.id if fine_record else None,
        fine_amount=float(fine_record.amount.as_yuan()) if fine_record else 0.0,
        fine_status=fine_record.status if fine_record else None,
        item_disposition=(
            "AVAILABLE" if allocated is None else f"RESERVED_TO:{allocated.reader_id}"
        ),
    )


@router.get(
    "/readers/me/loans",
    response_model=Page[LoanItem],
    summary="查询本人借阅",
    description="读者查询自己的在借与历史借阅（含逾期天数与罚款）。",
)
def list_my_loans(
    page_query: PageQuery = Depends(page_params),
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Page[LoanItem]:
    operator_id, operator_role = operator
    if operator_role is not Role.READER:
        raise PermissionDeniedError("only READER can use /loans/readers/me/loans")
    service = CirculationService(session, clock)
    rows, total = service.search_loans(
        operator_id,
        operator_role,
        page=page_query.page,
        size=page_query.size,
    )
    return Page[LoanItem].build([LoanItem(**row) for row in rows], total, page_query)


@router.get(
    "",
    response_model=Page[LoanItem],
    summary="借阅全量查询",
    description=(
        "馆员/管理员可查全馆（不传 reader_id 也行），支持按读者、证号、条码、"
        "关键字（读者姓名/学号/书名/条码）、状态、是否逾期、借出日期区间筛选；"
        "读者身份强制只查本人。"
    ),
)
def list_loans(
    reader_id: Optional[int] = Query(None, description="读者 ID"),
    card_no: Optional[str] = Query(None, description="借阅证号"),
    barcode: Optional[str] = Query(None, description="副本条码"),
    keyword: Optional[str] = Query(None, description="读者姓名/学号/书名/条码模糊匹配"),
    status: Optional[str] = Query(None, description="ACTIVE / RETURNED"),
    overdue_only: bool = Query(False, description="仅看逾期未还"),
    borrowed_from: Optional[date] = Query(None, description="借出日期起（含）"),
    borrowed_to: Optional[date] = Query(None, description="借出日期止（含）"),
    page_query: PageQuery = Depends(page_params),
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Page[LoanItem]:
    operator_id, operator_role = operator
    service = CirculationService(session, clock)
    rows, total = service.search_loans(
        operator_id,
        operator_role,
        reader_id=reader_id,
        card_no=card_no,
        barcode=barcode,
        keyword=keyword,
        status=status,
        overdue_only=overdue_only,
        borrowed_from=borrowed_from,
        borrowed_to=borrowed_to,
        page=page_query.page,
        size=page_query.size,
    )
    return Page[LoanItem].build([LoanItem(**row) for row in rows], total, page_query)


@router.get(
    "/{loan_id}",
    response_model=LoanItem,
    summary="借阅详情",
    description="单条借阅记录（含读者、书目、逾期与罚款）；读者只能查本人记录。",
)
def get_loan(
    loan_id: int,
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> LoanItem:
    operator_id, operator_role = operator
    service = CirculationService(session, clock)
    return LoanItem(**service.get_loan(operator_id, operator_role, loan_id))
