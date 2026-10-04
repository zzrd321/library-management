"""领域模型实体集中再导出。

依据：specs/05-domain-model.md §2.1（实体清单）；本包为领域层一部分，禁止 import Web/ORM 框架。
"""

from src.domain.model.borrow_card import BorrowCard
from src.domain.model.book_title import BookTitle
from src.domain.model.fine_record import FineRecord
from src.domain.model.library_item import Book, LibraryItem, Magazine, Thesis
from src.domain.model.loan import Loan
from src.domain.model.reader import Reader, StudentReader, TeacherReader
from src.domain.model.reservation import Reservation
from src.domain.model.staff import Librarian, SystemAdmin

__all__ = [
    "Reader",
    "StudentReader",
    "TeacherReader",
    "BorrowCard",
    "BookTitle",
    "LibraryItem",
    "Book",
    "Magazine",
    "Thesis",
    "Loan",
    "Reservation",
    "FineRecord",
    "Librarian",
    "SystemAdmin",
]
