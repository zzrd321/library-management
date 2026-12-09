"""馆藏副本 Controller（T15：按条码查副本、剔旧）。

依据：`docs/api/T10-接口契约-v1.md` §5.3；`docs/team/D-D1-接口适配层草案.md` §3（catalog）。
与 `/titles` 共用「图书编目与检索」标签，但路径前缀独立为 `/items`（契约冻结）。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_session, require_role
from src.api.schemas.catalog import ItemDetail
from src.application.catalog_service import CatalogService
from src.domain.common.enums import Role
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/items", tags=["图书编目与检索"])

_MANAGERS = (Role.LIBRARIAN, Role.SYSTEM_ADMIN)


@router.get(
    "/by-barcode/{barcode}",
    response_model=ItemDetail,
    summary="按条码查副本（工作台）",
    description="借还工作台扫描条码后一次返回副本状态、书名与位置。",
)
def get_item_by_barcode(
    barcode: str,
    operator: tuple[int, Role] = Depends(require_role(*_MANAGERS)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ItemDetail:
    service = CatalogService(session, clock)
    return ItemDetail(**service.find_item_by_barcode(operator[1], barcode))


@router.delete(
    "/{item_id}",
    status_code=204,
    response_model=None,
    summary="剔旧（逻辑删除副本）",
    description=(
        "在借/被预约时返回 409：`ITEM_NOT_AVAILABLE`（副本在借或被预留）"
        "或 `RESERVATION_NOT_ALLOWED`（标题下仍有有效预约）。"
    ),
)
def delete_item(
    item_id: int,
    operator: tuple[int, Role] = Depends(require_role(*_MANAGERS)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Response:
    service = CatalogService(session, clock)
    service.delete_item(operator[1], item_id)
    return Response(status_code=204)
