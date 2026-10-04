"""罚款 Controller（FR-015：查询未缴 + UC-015 手动结算 calculate）。

依据：specs/14-api-spec.md §2.6。Controller 仅做 DTO 组装 + 调用 FineService +
序列化；角色校验在应用服务层（BR-016 / NFR-003），本处 require_role 仅快速失败守卫。
calculate 返回 None（未超期）时回 204 No Content（14-api-spec 未明确定义，第 46 次日志决策）。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_session, require_role
from src.api.schemas.fine import (
    CalculateFineRequest,
    CalculateFineResponse,
    FineListView,
    FineView,
)
from src.application.fine_service import FineService
from src.domain.common.enums import Role
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/fines", tags=["fines"])


@router.get("", status_code=200, response_model=FineListView)
def list_unpaid_fines(
    reader_id: int = Query(...),
    status: str = Query("UNPAID"),
    operator: tuple[int, Role] = Depends(require_role(Role.LIBRARIAN, Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> FineListView:
    operator_id, operator_role = operator
    service = FineService(session, clock)
    records = service.list_unpaid(operator_id, operator_role, reader_id)
    items = [
        FineView(
            fine_id=r.id,
            loan_id=r.loan_id,
            item_type=r.item_type,
            overdue_days=r.overdue_days,
            daily_rate=float(r.daily_rate.as_yuan()),
            amount=float(r.amount.as_yuan()),
            status=r.status,
        )
        for r in records
    ]
    return FineListView(items=items)


@router.post("/calculate", status_code=200, response_model=None)
def calculate_fine(
    payload: CalculateFineRequest,
    operator: tuple[int, Role] = Depends(require_role(Role.LIBRARIAN, Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> "Response | CalculateFineResponse":
    operator_id, operator_role = operator
    service = FineService(session, clock)
    result = service.calculate(operator_id, operator_role, payload.loan_id)
    if result is None:
        return Response(status_code=204)
    return CalculateFineResponse(
        fine_id=result.id,
        loan_id=result.loan_id,
        item_type=result.item_type,
        overdue_days=result.overdue_days,
        daily_rate=float(result.daily_rate.as_yuan()),
        amount=float(result.amount.as_yuan()),
        status=result.status,
    )
