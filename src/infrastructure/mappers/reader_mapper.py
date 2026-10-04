"""ReaderORM ↔ Reader 双向转换（STI：reader_category 判别列）。

依据：specs/13-database-design.md §7.3（无关子类列置 NULL）；
specs/05-domain-model.md §7（继承与分类）。
- to_domain：经 ReaderFactory 按 reader_category 重建 StudentReader / TeacherReader；
  reader_no(str) → ReaderNumber；registered_at(str) → date。必传 orm.id（D-sti 修正2）。
- to_orm：按 isinstance(TeacherReader) 回填 department / grade，并将无关列置 NULL。
"""

from __future__ import annotations

from datetime import date

from src.domain.common.enums import ReaderCategory
from src.domain.common.reader_number import ReaderNumber
from src.domain.factory import ReaderFactory
from src.domain.model import Reader, TeacherReader
from src.infrastructure.orm_models.reader import ReaderORM


def to_domain(orm: ReaderORM) -> Reader:
    category = ReaderCategory(orm.reader_category)
    extra = (
        {"department": orm.department}
        if category == ReaderCategory.TEACHER
        else {"grade": orm.grade}
    )
    return ReaderFactory.create(
        category=category,
        reader_id=orm.id,
        name=orm.name,
        reader_number=ReaderNumber(orm.reader_no),
        contact=orm.contact,
        registered_at=date.fromisoformat(orm.registered_at),
        **extra,
    )


def to_orm(reader: Reader) -> ReaderORM:
    is_teacher = isinstance(reader, TeacherReader)
    return ReaderORM(
        id=reader.id,
        reader_no=str(reader.reader_number),
        name=reader.name,
        reader_category=reader.category.value,
        contact=reader.contact,
        grade=(None if is_teacher else reader.grade),
        department=(reader.department if is_teacher else None),
        registered_at=reader.registered_at.isoformat(),
        deleted=int(reader.deleted),
    )
