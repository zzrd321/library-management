"""ReaderRepository 集成测试。

覆盖：save + get_by_id 往返（id 正确分配）、逻辑删除后 get_by_id 返回 None（B 约束）、
find_by_reader_no / exists_by_reader_no。
"""

from __future__ import annotations

from datetime import date

from src.domain.common.enums import ReaderCategory
from src.domain.common.reader_number import ReaderNumber
from src.domain.factory import ReaderFactory
from src.infrastructure.clock import FixedClock
from src.infrastructure.orm_models.reader import ReaderORM
from src.infrastructure.repositories import ReaderRepositoryImpl


def _make_reader(reader_no: str, reader_id=None, deleted=False) -> object:
    return ReaderFactory.create(
        category=ReaderCategory.UNDERGRADUATE,
        reader_id=reader_id,
        name="张三",
        reader_number=ReaderNumber(reader_no),
        contact="13800000000",
        registered_at=date(2026, 9, 1),
        deleted=deleted,
    )


def test_save_and_get_by_id_roundtrip(session):
    repo = ReaderRepositoryImpl(session, FixedClock(date(2026, 9, 1)))
    reader = _make_reader("U20260001")
    saved = repo.save(reader)

    assert saved.id is not None
    fetched = repo.get_by_id(saved.id)
    assert fetched is not None
    assert fetched.id == saved.id
    assert fetched.reader_number.value == "U20260001"
    assert fetched.registered_at == date(2026, 9, 1)


def test_logical_deleted_reader_not_found(session):
    repo = ReaderRepositoryImpl(session, FixedClock(date(2026, 9, 1)))
    saved = repo.save(_make_reader("U20260002"))

    # 逻辑删除：重建同一 id 的实体并置 deleted=True 后再次 save（走更新路径）。
    repo.save(_make_reader("U20260002", reader_id=saved.id, deleted=True))

    assert repo.get_by_id(saved.id) is None


def test_find_and_exists_by_reader_no(session):
    repo = ReaderRepositoryImpl(session, FixedClock(date(2026, 9, 1)))
    repo.save(_make_reader("U20260003"))

    found = repo.find_by_reader_no("U20260003")
    assert found is not None
    assert found.reader_number.value == "U20260003"

    assert repo.exists_by_reader_no("U20260003") is True
    assert repo.exists_by_reader_no("U99999999") is False
