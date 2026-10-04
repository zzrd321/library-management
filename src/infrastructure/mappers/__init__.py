"""集中再导出 ORM ↔ 领域实体 Mapper。

注意：BorrowPolicy / FineRule 的 Mapper 已分别于 T-04 / T-05 落地并随下提供。
"""

from src.infrastructure.mappers.book_title_mapper import to_domain as book_title_to_domain
from src.infrastructure.mappers.book_title_mapper import to_orm as book_title_to_orm
from src.infrastructure.mappers.borrow_card_mapper import to_domain as borrow_card_to_domain
from src.infrastructure.mappers.borrow_card_mapper import to_orm as borrow_card_to_orm
from src.infrastructure.mappers.fine_record_mapper import to_domain as fine_record_to_domain
from src.infrastructure.mappers.fine_record_mapper import to_orm as fine_record_to_orm
from src.infrastructure.mappers.fine_rule_mapper import to_domain as fine_rule_to_domain
from src.infrastructure.mappers.fine_rule_mapper import to_orm as fine_rule_to_orm
from src.infrastructure.mappers.library_item_mapper import to_domain as library_item_to_domain
from src.infrastructure.mappers.library_item_mapper import to_orm as library_item_to_orm
from src.infrastructure.mappers.loan_mapper import to_domain as loan_to_domain
from src.infrastructure.mappers.loan_mapper import to_orm as loan_to_orm
from src.infrastructure.mappers.policy_mapper import to_domain as policy_to_domain
from src.infrastructure.mappers.policy_mapper import to_orm as policy_to_orm
from src.infrastructure.mappers.reader_mapper import to_domain as reader_to_domain
from src.infrastructure.mappers.reader_mapper import to_orm as reader_to_orm
from src.infrastructure.mappers.reservation_mapper import to_domain as reservation_to_domain
from src.infrastructure.mappers.reservation_mapper import to_orm as reservation_to_orm
from src.infrastructure.mappers.staff_mapper import (
    to_domain_librarian,
    to_domain_system_admin,
    to_orm_librarian,
    to_orm_system_admin,
)

__all__ = [
    "reader_to_domain",
    "reader_to_orm",
    "library_item_to_domain",
    "library_item_to_orm",
    "borrow_card_to_domain",
    "borrow_card_to_orm",
    "book_title_to_domain",
    "book_title_to_orm",
    "loan_to_domain",
    "loan_to_orm",
    "policy_to_domain",
    "policy_to_orm",
    "fine_rule_to_domain",
    "fine_rule_to_orm",
    "reservation_to_domain",
    "reservation_to_orm",
    "fine_record_to_domain",
    "fine_record_to_orm",
    "to_domain_librarian",
    "to_orm_librarian",
    "to_domain_system_admin",
    "to_orm_system_admin",
]
