"""领域工厂（无状态，封装分类 → 子类型的构造逻辑）。

依据：specs/07-architecture.md §8（Factory 模式：ReaderFactory / LibraryItemFactory）；
specs/05-domain-model.md §7（继承与分类关系）。
本模块属于领域层，仅依赖 src.domain.common / src.domain.model 与标准库，禁止 import Web/ORM 框架。

设计约束（T-02c 任务要求）：
- 工厂不引入隐藏时钟依赖（registered_at 由调用方经 Clock 注入，见 07-architecture §2.4 / 09-design-model §2.6）；
- 工厂不生成 id（id 默认 None，由 T-03 Repository.save 分配），不使用 uuid；
- 工厂不传 deleted（逻辑删除标记属持久化层职责，BR-014）；
- 必填值对象（reader_number / barcode）为 None 时抛 ValidationError，忠于领域不变量。
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from src.domain.common.barcode import Barcode
from src.domain.common.enums import ItemType, Language, ReaderCategory
from src.domain.common.errors import ValidationError
from src.domain.common.reader_number import ReaderNumber
from src.domain.model import Book, LibraryItem, Magazine, Reader, StudentReader, TeacherReader, Thesis


class ReaderFactory:
    """按 ReaderCategory 构造 StudentReader / TeacherReader（无状态）。"""

    _STUDENT_CATEGORIES = {
        ReaderCategory.JUNIOR_COLLEGE,
        ReaderCategory.UNDERGRADUATE,
        ReaderCategory.POSTGRADUATE,
        ReaderCategory.DOCTORAL,
    }

    @staticmethod
    def create(
        category: ReaderCategory,
        reader_id: Optional[int] = None,
        name: str = "",
        reader_number: Optional[ReaderNumber] = None,
        contact: Optional[str] = None,
        *,
        registered_at: date,
        **extra,
    ) -> Reader:
        """构造读者实体。

        registered_at 为必填（keyword-only）：系统日期由调用方经 Clock 注入，
        工厂内部不调用 date.today()，以保证可脱离系统时间独立测试。
        contact 透传：Reader.__init__ 的 contact 为必填 str，故 None 时默认 ""。
        reader_number 为必填值对象：None 抛 ValidationError（业务唯一键，空值非法）。
        """
        if not isinstance(category, ReaderCategory):
            raise ValidationError("category must be a ReaderCategory")
        if reader_number is None:
            raise ValidationError("reader_number is required to create a Reader")
        contact_value = contact if contact is not None else ""

        if category == ReaderCategory.TEACHER:
            return TeacherReader(
                id=reader_id,
                name=name,
                category=category,
                reader_number=reader_number,
                contact=contact_value,
                registered_at=registered_at,
                **extra,
            )
        if category in ReaderFactory._STUDENT_CATEGORIES:
            return StudentReader(
                id=reader_id,
                name=name,
                category=category,
                reader_number=reader_number,
                contact=contact_value,
                registered_at=registered_at,
                **extra,
            )
        raise ValidationError("unsupported ReaderCategory for factory")


class LibraryItemFactory:
    """按 ItemType 构造 Book / Magazine / Thesis（无状态）。"""

    _LANGUAGE_BY_ITEM_TYPE = {
        ItemType.CHINESE_BOOK: Language.CHINESE,
        ItemType.FOREIGN_BOOK: Language.FOREIGN,
        ItemType.CHINESE_MAGAZINE: Language.CHINESE,
        ItemType.FOREIGN_MAGAZINE: Language.FOREIGN,
    }

    @staticmethod
    def create(
        item_type: ItemType,
        item_id: Optional[int] = None,
        barcode: Optional[Barcode] = None,
        location: str = "",
        title_id: int = 0,
        **extra,
    ) -> LibraryItem:
        """构造馆藏副本实体。

        barcode 为必填值对象：None 抛 ValidationError（业务唯一键，空值非法）。
        language 由 item_type 推导（CHINESE_* → CHINESE，FOREIGN_* → FOREIGN）。
        子类专属属性（edition / issue_no / advisor / awarding_unit / degree）经 **extra 透传。
        """
        if not isinstance(item_type, ItemType):
            raise ValidationError("item_type must be an ItemType")
        if barcode is None:
            raise ValidationError("barcode is required to create a LibraryItem")

        if item_type in (ItemType.CHINESE_BOOK, ItemType.FOREIGN_BOOK):
            return Book(
                id=item_id,
                barcode=barcode,
                location=location,
                title_id=title_id,
                language=LibraryItemFactory._LANGUAGE_BY_ITEM_TYPE[item_type],
                **extra,
            )
        if item_type in (ItemType.CHINESE_MAGAZINE, ItemType.FOREIGN_MAGAZINE):
            return Magazine(
                id=item_id,
                barcode=barcode,
                location=location,
                title_id=title_id,
                language=LibraryItemFactory._LANGUAGE_BY_ITEM_TYPE[item_type],
                **extra,
            )
        if item_type == ItemType.THESIS:
            return Thesis(
                id=item_id,
                barcode=barcode,
                location=location,
                title_id=title_id,
                **extra,
            )
        raise ValidationError("unsupported ItemType for factory")
