"""T12 真库验收：真实 MySQL 异常 → 契约错误码。

依据：团队任务文档 T12「MySQL 1062/1451/1213/1205 映射」；`docs/api/T10-接口契约-v1.md` §4.3。

与 ``tests/api/test_error_contract.py``（模拟 errno）互补：本文件用**真实 MySQL**
制造 1062 / 1452，验证 errno 提取与响应映射整条链路；不依赖 API fixture。
"""

from __future__ import annotations

import json
from datetime import datetime

import pytest
from sqlalchemy.exc import IntegrityError

from src.api.error_handlers import _mysql_errno, _sqlalchemy_response
from src.infrastructure.orm_models.library_item import LibraryItemORM
from src.infrastructure.orm_models.reservation import ReservationORM


def _item(barcode: str) -> LibraryItemORM:
    return LibraryItemORM(
        barcode=barcode,
        title_id=1,
        item_type="CHINESE_BOOK",
        status="AVAILABLE",
    )


def test_real_1062_duplicate_barcode_maps_to_409(session, parents):
    session.add(_item("DUP-0001"))
    session.commit()

    session.add(_item("DUP-0001"))
    with pytest.raises(IntegrityError) as excinfo:
        session.commit()
    session.rollback()

    assert _mysql_errno(excinfo.value) == 1062
    response = _sqlalchemy_response(None, excinfo.value)
    body = json.loads(response.body)

    assert response.status_code == 409
    assert body["code"] == "DUPLICATE_KEY"
    assert body["details"]["mysql_errno"] == 1062
    # 条码唯一性由生成列索引保证（逻辑删除后可复用条码）
    assert "barcode" in body["details"].get("key", "")


def test_real_1452_missing_parent_maps_to_400(session, parents):
    session.add(
        ReservationORM(
            reader_id=1,
            title_id=999999,  # 不存在的标题 → 外键 1452
            created_at=datetime(2026, 9, 1, 8, 0),
            status="WAITING",
        )
    )
    with pytest.raises(IntegrityError) as excinfo:
        session.commit()
    session.rollback()

    assert _mysql_errno(excinfo.value) == 1452
    response = _sqlalchemy_response(None, excinfo.value)
    body = json.loads(response.body)

    assert response.status_code == 400
    assert body["code"] == "FK_CONSTRAINT"
    assert body["details"]["mysql_errno"] == 1452
