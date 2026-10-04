"""借阅流通 Controller（UC-011 办理借书）。

依据：specs/09-design-model.md §2.1；specs/14-api-spec.md §2.4。
Controller 仅做 DTO 校验 + 调用单一应用服务方法 + 序列化；
不做角色 / 状态 / 额度判断（全部在应用服务层）。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_operator, get_session, require_role
from src.api.schemas.circulation import (
    BorrowRequest,
    LoanListView,
    LoanSummaryView,
    LoanView,
    ReturnRequest,
    ReturnView,
)
from src.application.circulation_service import CirculationService
from src.domain.common.enums import Role
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/loans", tags=["circulation"])


def _to_summary(loan, barcode: str, fine_record, today) -> LoanSummaryView:
    return LoanSummaryView(
        loan_id=loan.id,
        item_barcode=barcode,
        borrowed_at=loan.borrowed_at.isoformat(),
        due_date=loan.due_date.isoformat(),
        returned_at=loan.returned_at.isoformat() if loan.returned_at else None,
        is_overdue=loan.is_overdue(today),
        fine_amount=float(fine_record.amount.as_yuan()) if fine_record else 0.0,
        fine_status=fine_record.status if fine_record else None,
    )


@router.post("", status_code=201, response_model=LoanView)
def borrow_book(
    payload: BorrowRequest,
    operator: tuple[int, Role] = Depends(require_role(Role.LIBRARIAN, Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> LoanView:
    operator_id, operator_role = operator
    service = CirculationService(session, clock)
    loan = service.borrow_book(
        operator_id=operator_id,
        operator_role=operator_role,
        reader_id=payload.reader_id,
        barcode=payload.barcode,
    )
    return LoanView(
        loan_id=loan.id,
        item_barcode=payload.barcode,
        due_date=loan.due_date.isoformat(),
        operator_id=loan.operator_id,
    )


@router.post("/{loan_id}/return", status_code=200, response_model=ReturnView)
def return_book(
    loan_id: int,
    payload: ReturnRequest,
    operator: tuple[int, Role] = Depends(require_role(Role.LIBRARIAN, Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ReturnView:
    operator_id, operator_role = operator
    service = CirculationService(session, clock)
    loan, fine_record, allocated, _ = service.return_book(
        operator_id=operator_id,
        operator_role=operator_role,
        reader_id=payload.reader_id,
        loan_id=loan_id,
    )
    return ReturnView(
        returned_at=loan.returned_at.isoformat(),
        overdue_days=loan.overdue_days(loan.returned_at) if loan.returned_at else 0,
        fine_amount=float(fine_record.amount.as_yuan()) if fine_record else 0.0,
        fine_status=fine_record.status if fine_record else None,
        item_disposition=(
            "AVAILABLE" if allocated is None else f"RESERVED_TO:{allocated.reader_id}"
        ),
    )


@router.get("/readers/me/loans", status_code=200, response_model=LoanListView)
def list_my_loans(
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> LoanListView:
    """读者查询本人借阅信息（UC-013，READER 本人）。"""
    operator_id, operator_role = operator
    service = CirculationService(session, clock)
    rows = service.list_loans(operator_id, operator_role, None)
    today = clock.today()
    items = [_to_summary(loan, barcode, fine, today) for loan, barcode, fine in rows]
    return LoanListView(items=items)


@router.get("", status_code=200, response_model=LoanListView)
def list_reader_loans(
    reader_id: int | None = Query(default=None),
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> LoanListView:
    """管理员/馆员查询指定读者借阅信息（UC-013）。

    reader_id 缺省时由应用服务层校验（LIBRARIAN/ADMIN 必填 → 400 VALIDATION_FAILED）。
    """
    operator_id, operator_role = operator
    service = CirculationService(session, clock)
    rows = service.list_loans(operator_id, operator_role, reader_id)
    today = clock.today()
    items = [_to_summary(loan, barcode, fine, today) for loan, barcode, fine in rows]
    return LoanListView(items=items)
