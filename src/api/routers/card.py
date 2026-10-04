"""借阅证 Controller（UC-002）。

依据：specs/09-design-model.md §2.1；specs/14-api-spec.md §2.2。
权限校验主入口在应用服务层；此处 require_role 仅作 Controller 层快速失败（见 dependencies.require_role）。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_session, require_role
from src.api.schemas.card import CardView, IssueCardRequest
from src.application.card_service import CardService
from src.domain.common.enums import Role
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/cards", tags=["cards"])


@router.post("", status_code=201, response_model=CardView)
def issue_card(
    payload: IssueCardRequest,
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> CardView:
    operator_id, operator_role = operator
    service = CardService(session, clock)
    card = service.issue_card(operator_id, operator_role, payload.reader_id)
    return CardView(
        card_no=card.card_no,
        status=card.status,
        issued_at=card.issued_at.isoformat(),
    )
