"""预约 Controller（UC-014）。

依据：specs/09-design-model.md §3.3（Controller 不含业务判断）；specs/14-api-spec.md §2.8。
仅做 DTO 语法校验 + 身份解析 + 调用单一应用服务方法 + 视图层排队位次计算 + 序列化响应。
队列位次为只读查询（视图关注点），非业务规则判定。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_operator, get_session
from src.api.schemas.reservation import ReservationView, ReserveRequest
from src.application.errors import PermissionDeniedError
from src.application.reservation_service import ReservationService
from src.domain.common.enums import Role
from src.domain.common.errors import ValidationError
from src.domain.repository.reservation_repository import ReservationRepository
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.reservation_repository import ReservationRepositoryImpl

router = APIRouter(prefix="/api/v1/reservations", tags=["reservations"])


@router.post("", status_code=201, response_model=ReservationView)
def create_reservation(
    payload: ReserveRequest,
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ReservationView:
    operator_id, operator_role = operator

    # 读者身份取自身；管理员必须显式指定 reader_id
    if payload.reader_id is not None:
        effective_reader_id = payload.reader_id
    else:
        effective_reader_id = operator_id

    if operator_role != Role.READER and payload.reader_id is None:
        raise ValidationError("reader_id is required for librarian/admin operator")

    service = ReservationService(session, clock)
    reservation = service.create_reservation(
        operator_id, operator_role, effective_reader_id, payload.title_id
    )

    # 视图层动态计算排队位次（只读查询，非业务判断）
    repo: ReservationRepository = ReservationRepositoryImpl(session, clock)
    active = sorted(repo.find_active_by_title(payload.title_id), key=lambda r: r.created_at)
    queue_position = next(i + 1 for i, r in enumerate(active) if r.id == reservation.id)

    return ReservationView(
        reservation_id=reservation.id,
        queue_position=queue_position,
        status=reservation.status,
    )
