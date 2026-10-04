"""ReaderFactory 单测：分类 → 子类型路由、必填约束、属性透传。"""

from datetime import date

import pytest

from src.domain.common.enums import ReaderCategory
from src.domain.common.errors import ValidationError
from src.domain.common.reader_number import ReaderNumber
from src.domain.factory import ReaderFactory
from src.domain.model import StudentReader, TeacherReader

REG_DATE = date(2026, 1, 1)


def test_teacher_category_returns_teacher_reader():
    r = ReaderFactory.create(
        ReaderCategory.TEACHER,
        reader_id=1,
        name="T",
        reader_number=ReaderNumber("T001"),
        registered_at=REG_DATE,
        department="CS",
    )
    assert isinstance(r, TeacherReader)
    assert r.category == ReaderCategory.TEACHER
    assert r.department == "CS"


def test_student_categories_return_student_reader():
    for cat in (
        ReaderCategory.JUNIOR_COLLEGE,
        ReaderCategory.UNDERGRADUATE,
        ReaderCategory.POSTGRADUATE,
        ReaderCategory.DOCTORAL,
    ):
        r = ReaderFactory.create(
            cat,
            name="S",
            reader_number=ReaderNumber("S001"),
            registered_at=REG_DATE,
            grade="2026",
        )
        assert isinstance(r, StudentReader)
        assert r.category == cat
        assert r.grade == "2026"


def test_invalid_category_raises():
    with pytest.raises(ValidationError):
        ReaderFactory.create("NOT_A_CATEGORY", reader_number=ReaderNumber("X1"), registered_at=REG_DATE)


def test_attributes_and_defaults():
    r = ReaderFactory.create(
        ReaderCategory.UNDERGRADUATE,
        reader_id=None,
        name="Alice",
        reader_number="2021001",
        contact=None,
        registered_at=REG_DATE,
    )
    assert r.id is None
    assert r.name == "Alice"
    assert r.reader_number == ReaderNumber("2021001")
    assert r.contact == ""  # None 透传默认 ""
    assert r.registered_at == REG_DATE
    assert r.deleted is False  # 工厂不传 deleted，默认 False
