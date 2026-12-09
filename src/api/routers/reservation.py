"""预约 Controller（UC-014 + T17 列表/取消/过期释放）。

依据：`docs/api/T10-接口契约-v1.md` §5.5；`docs/team/D-D1-接口适配层草案.md` §3（reservations）。
权限与数据归属在应用服务层；此处 require_role 仅快速失败。
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_operator, get_session, require_role
from src.api.schemas.common import Page, PageQuery, page_params
from src.api.schemas.reservation import (
    ReleaseExpiredResult,
    ReservationItem,
    ReserveRequest,
)
from src.application.reservation_service import ReservationService
from src.domain.common.enums import Role
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/reservations", tags=["预约"])


@router.get(
    "",
    response_model=Page[ReservationItem],
    summary="预约列表",
    description=(
        "按读者/标题/状态/关键字分页查询；返回 FIFO 名次 queue_position。"
        "读者身份强制只查本人。"
    ),
)
def list_reservations(
    reader_id: Optional[int] = Query(None, description="读者 ID"),
    title_id: Optional[int] = Query(None, description="图书标题 ID"),
    status: Optional[str] = Query(
        None, description="WAITING / READY / CANCELLED / FULFILLED"
    ),
    keyword: Optional[str] = Query(None, description="读者姓名/学号/书名模糊匹配"),
    page_query: PageQuery = Depends(page_params),
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Page[ReservationItem]:
    operator_id, operator_role = operator
    service = ReservationService(session, clock)
    rows, total = service.search(
        operator_id,
        operator_role,
        reader_id=reader_id,
        title_id=title_id,
        status=status,
        keyword=keyword,
        page=page_query.page,
        size=page_query.size,
    )
    return Page[ReservationItem].build([ReservationItem(**row) for row in rows], total, page_query)


@router.get(
    "/me",
    response_model=Page[ReservationItem],
    summary="我的预约",
    description="读者查询本人的预约记录（含 FIFO 名次）。",
)
def list_my_reservations(
    status: Optional[str] = Query(None, description="预约状态筛选"),
    page_query: PageQuery = Depends(page_params),
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Page[ReservationItem]:
    operator_id, operator_role = operator
    service = ReservationService(session, clock)
    rows, total = service.my_reservations(
        operator_id,
        operator_role,
        status=status,
        page=page_query.page,
        size=page_query.size,
    )
    return Page[ReservationItem].build([ReservationItem(**row) for row in rows], total, page_query)


@router.post(
    "",
    status_code=201,
    response_model=ReservationItem,
    summary="预约图书",
    description=(
        "仅当标题下无可借副本时允许预约；有效预约上限 3；同标题不可重复预约。"
        "读者只能为自己预约，馆员/管理员须指定 reader_id。"
    ),
)
def create_reservation(
    payload: ReserveRequest,
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ReservationItem:
    operator_id, operator_role = operator
    service = ReservationService(session, clock)
    reader_id = payload.reader_id if payload.reader_id is not None else operator_id
    reservation = service.create_reservation(
        operator_id=operator_id,
        operator_role=operator_role,
        reader_id=reader_id,
        title_id=payload.title_id,
    )
    return ReservationItem(**service.get(operator_id, operator_role, reservation.id))


@router.post(
    "/release-expired",
    response_model=ReleaseExpiredResult,
    summary="立即释放过期预约",
    description="管理员手动触发：READY 超过保留期（3 天）→ CANCELLED，并顺延下一位。",
)
def release_expired(
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ReleaseExpiredResult:
    service = ReservationService(session, clock)
    return ReleaseExpiredResult(released=service.release_expired(operator[1]))


@router.post(
    "/{reservation_id}/cancel",
    response_model=ReservationItem,
    summary="取消预约",
    description="WAITING/READY 可取消；取消后可再次预约同一标题。已终态再取消返回 400。",
)
def cancel_reservation(
    reservation_id: int,
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ReservationItem:
    operator_id, operator_role = operator
    service = ReservationService(session, clock)
    return ReservationItem(
        **service.cancel(operator_id, operator_role, reservation_id)
    )
