"""导入导出 DTO（T21）。

依据：`docs/api/T10-接口契约-v1.md` §5.10；`docs/team/D-D1-接口适配层草案.md` §2（ImportLogItem）。
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class ImportErrorRow(BaseModel):
    row: int
    field: str
    reason: str


class ImportLogItem(BaseModel):
    log_id: int
    target_table: str
    file_name: Optional[str]
    total_rows: int
    success_rows: int
    failed_rows: int
    status: str
    started_at: Optional[str]
    finished_at: Optional[str]
    errors: list[ImportErrorRow] = []
