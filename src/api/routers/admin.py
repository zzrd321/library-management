"""管理员 Controller（UC-004 添加馆员 + T19 列表/删除）。

依据：`docs/api/T10-接口契约-v1.md` §5.8；`docs/team/D-D1-接口适配层草案.md` §3（admins）。
全部接口仅 SYSTEM_ADMIN。
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_session, require_role
from src.api.schemas.admin import AddAdminRequest, AdminItem
from src.api.schemas.common import Page, PageQuery, page_params
from src.application.admin_service import AdminService
from src.domain.common.enums import Role
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/admins", tags=["管理员"])


@router.get(
    "",
    response_model=Page[AdminItem],
    summary="管理员列表",
    description="馆员账号列表（分页，支持工号/姓名关键字）。",
)
def list_admins(
    keyword: Optional[str] = Query(None, description="工号/姓名模糊匹配"),
    page_query: PageQuery = Depends(page_params),
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Page[AdminItem]:
    service = AdminService(session, clock)
    rows, total = service.list_admins(
        operator[1], keyword=keyword, page=page_query.page, size=page_query.size
    )
    return Page[AdminItem].build([AdminItem(**row) for row in rows], total, page_query)


@router.post(
    "",
    status_code=201,
    response_model=AdminItem,
    summary="添加馆员账号",
    description="staff_no 唯一；password 必填（bcrypt 入库，可直接登录）。",
)
def add_librarian(
    payload: AddAdminRequest,
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> AdminItem:
    service = AdminService(session, clock)
    row = service.add_librarian(
        operator[0],
        operator[1],
        payload.staff_no,
        payload.name,
        payload.password,
        payload.role or "LIBRARIAN",
    )
    return AdminItem(**row)


@router.delete(
    "/{admin_id}",
    status_code=204,
    response_model=None,
    summary="删除馆员账号（逻辑删除）",
    description="不能删除自己（400 SELF_DELETE）。删除后该账号无法登录。",
)
def delete_admin(
    admin_id: int,
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Response:
    service = AdminService(session, clock)
    service.delete_admin(operator[0], operator[1], admin_id)
    return Response(status_code=204)
