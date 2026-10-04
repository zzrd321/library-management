"""管理员操作 Controller（UC-004 添加图书管理员，FR-004）。

依据：specs/14-api-spec.md §2.2。Controller 仅做 DTO 组装 + 调用 AdminService +
序列化；角色校验在应用服务层（BR-016 / NFR-003），本处 require_role 仅快速失败守卫。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_session, require_role
from src.api.schemas.admin import AddLibrarianRequest, LibrarianView
from src.application.admin_service import AdminService
from src.domain.common.enums import Role
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/admins", tags=["admins"])


@router.post("", status_code=201, response_model=LibrarianView)
def add_librarian(
    payload: AddLibrarianRequest,
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> LibrarianView:
    operator_id, operator_role = operator
    service = AdminService(session, clock)
    librarian = service.add_librarian(
        operator_id, operator_role, payload.staff_no, payload.name
    )
    return LibrarianView(
        librarian_id=librarian.id,
        staff_no=librarian.staff_no,
        name=librarian.name,
        role=librarian.role,
    )
