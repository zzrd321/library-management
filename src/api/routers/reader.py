"""读者 Controller（UC-001 注册 + T13 列表/详情/编辑/删除/按证号查询）。

依据：`docs/api/T10-接口契约-v1.md` §5.1；`docs/team/D-D1-接口适配层草案.md` §3（readers 模块）。
仅做 DTO 语法校验 + 调用单一应用服务方法 + 序列化；业务判定（角色、在借/欠费）在应用服务层。

注意路由顺序：`/by-card/{card_no}` 必须声明在 `/{reader_id}` 之前，否则会被后者吞掉。
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_session, require_role
from src.api.schemas.common import Page, PageQuery, page_params
from src.api.schemas.reader import (
    ReaderDetail,
    ReaderListItem,
    ReaderWorkbenchCard,
    RegisterReaderRequest,
    UpdateReaderRequest,
)
from src.application.reader_service import ReaderService
from src.domain.common.enums import Role
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/readers", tags=["读者"])

_MANAGERS = (Role.LIBRARIAN, Role.SYSTEM_ADMIN)


@router.get(
    "",
    response_model=Page[ReaderListItem],
    summary="读者列表",
    description=(
        "分页查询读者，附借阅证状态、在借数、额度、逾期、欠费与有效预约数。"
        "card_status 支持 ACTIVE/LOST/FROZEN/CANCELLED，以及 NONE（无有效证）。"
    ),
)
def list_readers(
    keyword: Optional[str] = Query(None, description="学号/姓名/联系方式模糊匹配"),
    reader_category: Optional[str] = Query(
        None, description="读者类别（JUNIOR_COLLEGE / UNDERGRADUATE / …）"
    ),
    card_status: Optional[str] = Query(
        None, description="借阅证状态，含 NONE（无有效证）"
    ),
    has_overdue: bool = Query(False, description="仅看有逾期的读者"),
    include_deleted: bool = Query(False, description="是否包含已逻辑删除的读者"),
    page_query: PageQuery = Depends(page_params),
    operator: tuple[int, Role] = Depends(require_role(*_MANAGERS)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Page[ReaderListItem]:
    service = ReaderService(session, clock)
    rows, total = service.search(
        operator[1],
        keyword=keyword,
        category=reader_category,
        card_status=card_status,
        has_overdue=has_overdue,
        include_deleted=include_deleted,
        page=page_query.page,
        size=page_query.size,
    )
    return Page[ReaderListItem].build(
        [ReaderListItem(**row) for row in rows], total, page_query
    )


@router.post(
    "",
    status_code=201,
    response_model=ReaderListItem,
    summary="注册读者",
    description="创建读者账号（学号/工号唯一，冲突返回 409 DUPLICATE_KEY）。注册阶段无需身份头。",
)
def register_reader(
    payload: RegisterReaderRequest,
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ReaderListItem:
    service = ReaderService(session, clock)
    reader = service.register(
        reader_no=payload.reader_no,
        name=payload.name,
        reader_category=payload.reader_category,
        contact=payload.contact,
        grade=payload.grade,
        department=payload.department,
    )
    return ReaderListItem(**service.snapshot(reader.id))


@router.get(
    "/by-card/{card_no}",
    response_model=ReaderWorkbenchCard,
    summary="按借阅证号查读者（工作台）",
    description=(
        "借还工作台专用：一次返回读者、证状态、额度、在借数、逾期天数、欠费与预约数。"
        "证号不存在返回 404；注销/冻结的证仍返回，由前端提示状态。"
    ),
)
def get_reader_by_card(
    card_no: str,
    operator: tuple[int, Role] = Depends(require_role(*_MANAGERS)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ReaderWorkbenchCard:
    service = ReaderService(session, clock)
    row = service.find_by_card(operator[1], card_no)
    row["has_overdue"] = row["overdue_count"] > 0
    return ReaderWorkbenchCard(**row)


@router.get(
    "/{reader_id}",
    response_model=ReaderDetail,
    summary="读者详情",
    description="读者全字段 + 借阅证 + 在借明细（含书名与条码）。",
)
def get_reader(
    reader_id: int,
    operator: tuple[int, Role] = Depends(require_role(*_MANAGERS)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ReaderDetail:
    service = ReaderService(session, clock)
    return ReaderDetail(**service.get_detail(operator[1], reader_id))


@router.put(
    "/{reader_id}",
    response_model=ReaderDetail,
    summary="编辑读者",
    description=(
        "修改姓名/联系方式/年级/院系；reader_no 不可修改，未提供的字段保持不变。"
        "不会改动口令哈希。"
    ),
)
def update_reader(
    reader_id: int,
    payload: UpdateReaderRequest,
    operator: tuple[int, Role] = Depends(require_role(*_MANAGERS)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ReaderDetail:
    service = ReaderService(session, clock)
    changes = payload.model_dump(exclude_unset=True)
    return ReaderDetail(**service.update(operator[1], reader_id, changes))


@router.delete(
    "/{reader_id}",
    status_code=204,
    response_model=None,
    summary="删除读者（逻辑删除）",
    description="有在借或未缴罚款时返回 409 BUSINESS_RULE_VIOLATION（details.reason=INFLIGHT_BUSINESS）。",
)
def delete_reader(
    reader_id: int,
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Response:
    service = ReaderService(session, clock)
    service.deactivate(operator[1], reader_id)
    return Response(status_code=204)
