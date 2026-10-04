"""读者 Controller（UC-001）。

依据：specs/09-design-model.md §2.1（Controller 不含业务判断）；
specs/14-api-spec.md §2.1。仅做 DTO 语法校验 + 调用单一应用服务方法 + 序列化响应。
杜绝业务规则判定、Repository 直接访问与 SQL（constitution 第 5 条）。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_session
from src.api.schemas.reader import ReaderView, RegisterReaderRequest
from src.application.reader_service import ReaderService
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/readers", tags=["readers"])


@router.post("", status_code=201, response_model=ReaderView)
def register_reader(
    payload: RegisterReaderRequest,
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ReaderView:
    service = ReaderService(session, clock)
    reader = service.register(
        reader_no=payload.reader_no,
        name=payload.name,
        reader_category=payload.reader_category,
        contact=payload.contact,
    )
    return ReaderView(
        reader_id=reader.id,
        reader_no=str(reader.reader_number),
        name=reader.name,
        reader_category=reader.category,
        contact=reader.contact,
        registered_at=reader.registered_at.isoformat(),
    )
