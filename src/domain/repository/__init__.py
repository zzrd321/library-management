"""Repository 抽象接口（领域层定义，基础设施层实现）。

依据：specs/09-design-model.md §2.3、§4.6；specs/07-architecture.md §2.3（隔离 ORM 与领域模型）。
本包仅声明抽象接口，不 import 任何 Web/ORM 框架；BorrowPolicy/FineRule 实体由 T-04/T-05 实现，
对应接口以前向引用声明（见各文件内 TYPE_CHECKING）。
"""

from src.domain.repository.borrow_card_repository import BorrowCardRepository
from src.domain.repository.book_title_repository import BookTitleRepository
from src.domain.repository.borrow_policy_repository import BorrowPolicyRepository
from src.domain.repository.fine_record_repository import FineRecordRepository
from src.domain.repository.fine_rule_repository import FineRuleRepository
from src.domain.repository.library_item_repository import LibraryItemRepository
from src.domain.repository.loan_repository import LoanRepository
from src.domain.repository.reader_repository import ReaderRepository
from src.domain.repository.reservation_repository import ReservationRepository

__all__ = [
    "ReaderRepository",
    "BorrowCardRepository",
    "BookTitleRepository",
    "LibraryItemRepository",
    "LoanRepository",
    "ReservationRepository",
    "FineRecordRepository",
    "BorrowPolicyRepository",
    "FineRuleRepository",
]
