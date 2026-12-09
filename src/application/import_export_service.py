"""导入导出应用服务（T21）。

依据：`docs/api/T10-接口契约-v1.md` §5.10；`docs/team/D-D1-接口缺口清单-给B.md` §3.11。

策略：
- **整批事务**：先全量校验，任一行非法 → 整批不落库，写 FAILED 日志并返回逐行原因；
- 校验通过 → 批量插入 + 写 SUCCESS 日志，同事务提交；
- 导入日志写 ``import_logs``（A 的 T04 建表），错误报告存 JSON 列；
- 模板与导出均为 UTF-8 BOM CSV，Excel 直接可读。
"""

from __future__ import annotations

import csv
import io
from datetime import datetime
from typing import Optional

from src.application.errors import PermissionDeniedError
from src.domain.common.enums import ItemType, ReaderCategory, Role
from src.domain.common.errors import ValidationError
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.import_export_repository import (
    ImportExportRepository,
)

_TEMPLATE_HEADERS = {
    "readers": ["reader_no", "name", "reader_category", "contact", "grade", "department"],
    "items": ["title_id", "barcode", "location", "item_type"],
}
_TEMPLATE_EXAMPLES = {
    "readers": ["20260001", "张三", "UNDERGRADUATE", "13800000000", "2024级", ""],
    "items": ["1", "B0001", "A-01-01", "CHINESE_BOOK"],
}
_EXPORT_HEADERS = {
    "readers": ["reader_no", "name", "reader_category", "contact", "grade", "department"],
    "loans": [
        "loan_id",
        "reader_no",
        "reader_name",
        "barcode",
        "title",
        "borrowed_at",
        "due_date",
        "returned_at",
        "status",
    ],
    "fines": [
        "fine_id",
        "loan_id",
        "reader_no",
        "reader_name",
        "item_type",
        "overdue_days",
        "amount",
        "status",
        "paid_at",
    ],
}


class ImportExportService:
    def __init__(self, session, clock: Clock) -> None:
        self._session = session
        self._clock = clock
        self._repo = ImportExportRepository(session)

    # ------------------------------------------------------------------ 模板
    def template(self, target: str) -> tuple[str, str]:
        headers = _TEMPLATE_HEADERS.get(target)
        if headers is None:
            raise ValidationError("target must be readers or items")
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(headers)
        writer.writerow(_TEMPLATE_EXAMPLES[target])
        return f"{target}-template.csv", "\ufeff" + buffer.getvalue()

    # ------------------------------------------------------------------ 导入
    def import_csv(
        self,
        *,
        target: str,
        file_name: Optional[str],
        content: bytes,
        operator_id: int,
        operator_role: Role,
    ) -> dict:
        self._require_admin(operator_role)
        if target not in ("readers", "items"):
            raise ValidationError("target must be readers or items")

        started = self._clock.now()
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValidationError("file must be UTF-8 encoded CSV")

        rows = list(csv.DictReader(io.StringIO(text)))
        errors: list[dict] = []
        valid_rows: list[dict] = []

        if target == "readers":
            seen: set[str] = set()
            for index, raw in enumerate(rows, start=2):  # 第 1 行为表头
                error = self._validate_reader_row(raw, seen)
                if error:
                    errors.append({"row": index, **error})
                else:
                    valid_rows.append(raw)
                    seen.add(raw["reader_no"].strip())
        else:
            seen_barcodes: set[str] = set()
            for index, raw in enumerate(rows, start=2):
                error = self._validate_item_row(raw, seen_barcodes)
                if error:
                    errors.append({"row": index, **error})
                else:
                    valid_rows.append(raw)
                    seen_barcodes.add(raw["barcode"].strip())

        target_table = "readers" if target == "readers" else "library_items"
        total = len(rows)

        if errors:
            self._session.rollback()
            log = self._write_log(
                operator_id=operator_id,
                operator_role=operator_role,
                target_table=target_table,
                file_name=file_name,
                total_rows=total,
                success_rows=0,
                failed_rows=total,
                status="FAILED",
                errors=errors,
                started_at=started,
            )
            self._session.commit()
            return log

        try:
            if target == "readers":
                self._repo.insert_readers(valid_rows)
            else:
                self._repo.insert_items(valid_rows)
            log = self._write_log(
                operator_id=operator_id,
                operator_role=operator_role,
                target_table=target_table,
                file_name=file_name,
                total_rows=total,
                success_rows=total,
                failed_rows=0,
                status="SUCCESS",
                errors=[],
                started_at=started,
            )
            self._session.commit()
            return log
        except Exception:
            self._session.rollback()
            raise

    # ------------------------------------------------------------------ 日志
    def list_logs(self, operator_role: Role, *, page: int = 1, size: int = 20):
        self._require_admin(operator_role)
        return self._repo.list_logs(page=page, size=size)

    # ------------------------------------------------------------------ 导出
    def export(self, kind: str, operator_role: Role) -> tuple[str, str]:
        self._require_admin(operator_role)
        headers = _EXPORT_HEADERS.get(kind)
        if headers is None:
            raise ValidationError("kind must be loans, fines or readers")

        if kind == "readers":
            rows = self._repo.export_readers()
        elif kind == "loans":
            rows = self._repo.export_loans()
        else:
            rows = self._repo.export_fines()

        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)
        return f"{kind}-{self._clock.today().isoformat()}.csv", "\ufeff" + buffer.getvalue()

    # ------------------------------------------------------------------ 内部
    @staticmethod
    def _require_admin(operator_role: Role) -> None:
        if operator_role is not Role.SYSTEM_ADMIN:
            raise PermissionDeniedError("only SYSTEM_ADMIN can import/export data")

    def _validate_reader_row(self, raw: dict, seen: set[str]) -> Optional[dict]:
        reader_no = (raw.get("reader_no") or "").strip()
        name = (raw.get("name") or "").strip()
        category = (raw.get("reader_category") or "").strip()

        if not reader_no:
            return {"field": "reader_no", "reason": "必填"}
        if reader_no in seen or self._repo.exists_reader_no(reader_no):
            return {"field": "reader_no", "reason": f"学号已存在：{reader_no}"}
        if not name:
            return {"field": "name", "reason": "必填"}
        try:
            ReaderCategory(category)
        except ValueError:
            return {"field": "reader_category", "reason": f"非法枚举：{category}"}
        raw["reader_no"] = reader_no
        raw["name"] = name
        raw["reader_category"] = category
        return None

    def _validate_item_row(self, raw: dict, seen: set[str]) -> Optional[dict]:
        title_id = (raw.get("title_id") or "").strip()
        barcode = (raw.get("barcode") or "").strip()
        item_type = (raw.get("item_type") or "").strip()

        if not title_id.isdigit():
            return {"field": "title_id", "reason": "必须是整数"}
        if not self._repo.title_exists(int(title_id)):
            return {"field": "title_id", "reason": f"标题不存在：{title_id}"}
        if not barcode:
            return {"field": "barcode", "reason": "必填"}
        if barcode in seen or self._repo.exists_barcode(barcode):
            return {"field": "barcode", "reason": f"条码已存在：{barcode}"}
        try:
            ItemType(item_type)
        except ValueError:
            return {"field": "item_type", "reason": f"非法枚举：{item_type}"}
        raw["title_id"] = title_id
        raw["barcode"] = barcode
        raw["item_type"] = item_type
        return None

    def _write_log(self, **kwargs) -> dict:
        kwargs["finished_at"] = self._clock.now()
        return self._repo.write_log(**kwargs)
