"""集中导出 11 张表的 ORM 模型，并注册到 Base.metadata。

只要本模块被 import（测试 conftest 或 seed 脚本），所有表即登记到
``Base.metadata``，供 ``Base.metadata.create_all(engine)`` 建表。
"""

from src.infrastructure.orm_models.borrow_card import BorrowCardORM
from src.infrastructure.orm_models.borrow_policy import BorrowPolicyORM
from src.infrastructure.orm_models.book_title import BookTitleORM
from src.infrastructure.orm_models.fine_record import FineRecordORM
from src.infrastructure.orm_models.fine_rule import FineRuleORM
from src.infrastructure.orm_models.import_log import ImportLogORM
from src.infrastructure.orm_models.librarian import LibrarianORM
from src.infrastructure.orm_models.library_item import LibraryItemORM
from src.infrastructure.orm_models.loan import LoanORM
from src.infrastructure.orm_models.reader import ReaderORM
from src.infrastructure.orm_models.reservation import ReservationORM
from src.infrastructure.orm_models.system_admin import SystemAdminORM

__all__ = [
    "ReaderORM",
    "BorrowCardORM",
    "LibrarianORM",
    "SystemAdminORM",
    "BookTitleORM",
    "LibraryItemORM",
    "LoanORM",
    "ReservationORM",
    "BorrowPolicyORM",
    "FineRuleORM",
    "FineRecordORM",
    "ImportLogORM",
]
