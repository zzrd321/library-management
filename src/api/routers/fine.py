"""罚款查询 Controller（FR-015 查询部分）。

依据：specs/14-api-spec.md §2.6。Controller 仅做 DTO 组装 + 调用 FineService +
序列化；角色校验在应用服务层（BR-016 / NFR-003），本处 require_role 仅快速失败守卫。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_session, require_role
from src.api.schemas.fine import FineListView, FineView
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
