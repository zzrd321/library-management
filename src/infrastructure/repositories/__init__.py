"""集中再导出 9 个 Repository 实现类（基础设施层 SQLAlchemy 实现）。

依据：T-03b 计划 E.10。应用服务层（T-06+）通过 FastAPI Depends 注入 Session 与 Clock 后，
实例化这些实现类；抽象接口仍由 src.domain.repository 定义（依赖倒置）。
"""

from src.domain.repository.borrow_policy_repository import BorrowPolicyRepository
from src.domain.repository.fine_rule_repository import FineRuleRepository
from src.infrastructure.repositories.book_title_repository import BookTitleRepositoryImpl
from src.infrastructure.repositories.borrow_card_repository import BorrowCardRepositoryImpl
from src.infrastructure.repositories.borrow_policy_repository import BorrowPolicyRepositoryImpl
from src.infrastructure.repositories.fine_record_repository import FineRecordRepositoryImpl
from src.infrastructure.repositories.fine_rule_repository import FineRuleRepositoryImpl
from src.infrastructure.repositories.library_item_repository import LibraryItemRepositoryImpl
from src.infrastructure.repositories.loan_repository import LoanRepositoryImpl
from src.infrastructure.repositories.reader_repository import ReaderRepositoryImpl
from src.infrastructure.repositories.reservation_repository import ReservationRepositoryImpl

__all__ = [
    "BorrowPolicyRepository",  # 抽象接口再导出（依赖倒置；H.4 校验 import 用）
    "FineRuleRepository",  # 抽象接口再导出（依赖倒置；H.4 校验 import 用）
    "ReaderRepositoryImpl",
    "BorrowCardRepositoryImpl",
    "BookTitleRepositoryImpl",
    "LibraryItemRepositoryImpl",
    "LoanRepositoryImpl",
    "ReservationRepositoryImpl",
    "FineRecordRepositoryImpl",
    "BorrowPolicyRepositoryImpl",
    "FineRuleRepositoryImpl",
]
