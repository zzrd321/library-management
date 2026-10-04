"""借阅流通 Controller（UC-011 办理借书）。

依据：specs/09-design-model.md §2.1；specs/14-api-spec.md §2.4。
Controller 仅做 DTO 校验 + 调用单一应用服务方法 + 序列化；
不做角色 / 状态 / 额度判断（全部在应用服务层）。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_session, require_role
from src.api.schemas.circulation import BorrowRequest, LoanView
from src.application.circulation_service import CirculationService
from src.domain.common.enums import Role
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/loans", tags=["circulation"])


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
