"""系统工具 Controller（T21：CSV 模板 / 导入 / 导入日志 / 导出）。

依据：`docs/api/T10-接口契约-v1.md` §5.10；`docs/team/D-D1-接口缺口清单-给B.md` §3.11。
全部接口仅 SYSTEM_ADMIN。

导入请求体支持两种形式（契约以 multipart 为准）：
1. `multipart/form-data`，文件字段名 `file`（前端 FormData，标准用法）；
2. 原始 CSV（`Content-Type: text/csv`，文件名走 `?filename=`）——为无 `python-multipart`
   的环境保留的兼容通道（本机限制见 docs/team/B-进度与通知记录.md §13），行为与 multipart 完全一致。
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_operator, get_session, require_role
from src.api.multipart import MultipartParseError, parse_single_file
from src.api.schemas.common import Page, PageQuery, page_params
from src.api.schemas.imports import ImportLogItem
from src.application.import_export_service import ImportExportService
from src.domain.common.enums import Role
from src.domain.common.errors import ValidationError
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/admin", tags=["系统工具"])


def _csv_response(filename: str, content: str) -> Response:
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


async def _read_csv_request(
    request: Request, filename: Optional[str]
) -> tuple[Optional[str], bytes]:
    """从 multipart（字段 file）或原始 CSV 请求体取出内容。"""
    body = await request.body()
    content_type = request.headers.get("content-type", "")
    if content_type.startswith("multipart/form-data"):
        try:
            parsed_name, content = parse_single_file(content_type, body, field="file")
        except MultipartParseError as exc:
            raise ValidationError(str(exc))
        if not content:
            raise ValidationError("multipart field 'file' is required")
        return (parsed_name or filename), content
    return filename, body


@router.get(
    "/import/template",
    summary="下载导入模板",
    description="target=readers|items；返回带示例行的 UTF-8 BOM CSV。",
)
def download_template(
    target: str = Query("readers", description="readers 或 items"),
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Response:
    service = ImportExportService(session, clock)
    filename, content = service.template(target)
    return _csv_response(filename, content)


@router.post(
    "/import/readers",
    response_model=ImportLogItem,
    summary="导入读者（CSV）",
    description=(
        "multipart 字段名 `file`（也兼容原始 text/csv 请求体）。"
        "整批事务：任一行校验失败则整批不落库，返回 FAILED 日志与逐行原因。"
    ),
)
async def import_readers(
    request: Request,
    filename: Optional[str] = Query(None, description="源文件名（multipart 时取文件头）"),
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ImportLogItem:
    name, content = await _read_csv_request(request, filename)
    service = ImportExportService(session, clock)
    return ImportLogItem(
        **service.import_csv(
            target="readers",
            file_name=name,
            content=content,
            operator_id=operator[0],
            operator_role=operator[1],
        )
    )


@router.post(
    "/import/items",
    response_model=ImportLogItem,
    summary="导入馆藏副本（CSV）",
    description=(
        "multipart 字段名 `file`；列：title_id,barcode,location,item_type；整批事务。"
    ),
)
async def import_items(
    request: Request,
    filename: Optional[str] = Query(None, description="源文件名（multipart 时取文件头）"),
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> ImportLogItem:
    name, content = await _read_csv_request(request, filename)
    service = ImportExportService(session, clock)
    return ImportLogItem(
        **service.import_csv(
            target="items",
            file_name=name,
            content=content,
            operator_id=operator[0],
            operator_role=operator[1],
        )
    )


@router.get(
    "/import/logs",
    response_model=Page[ImportLogItem],
    summary="导入批次日志",
    description="按批次倒序分页；errors 为逐行原因（JSON 列）。",
)
def list_import_logs(
    page_query: PageQuery = Depends(page_params),
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Page[ImportLogItem]:
    service = ImportExportService(session, clock)
    rows, total = service.list_logs(
        operator[1], page=page_query.page, size=page_query.size
    )
    return Page[ImportLogItem].build([ImportLogItem(**row) for row in rows], total, page_query)


@router.get(
    "/export/{kind}",
    summary="导出 CSV",
    description="kind=loans|fines|readers；返回带 BOM 的 CSV 附件。",
)
def export_data(
    kind: str,
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> Response:
    service = ImportExportService(session, clock)
    filename, content = service.export(kind, operator[1])
    return _csv_response(filename, content)
