"""接口请求/响应 DTO（Pydantic Schema）。

项目约定（T-06）：请求 DTO 枚举字段使用 str，由应用服务层转换为领域枚举；
响应 DTO 枚举字段直接使用领域枚举。理由：14-api-spec §1.3 要求语法错误返回 400，
而 Pydantic 默认对枚举校验返回 422。
"""

from src.api.schemas.card import CardView, IssueCardRequest
from src.api.schemas.catalog import (
    AddItemRequest,
    CreateTitleRequest,
    ItemView,
    TitleListView,
    TitleSearchResult,
    TitleView,
)
from src.api.schemas.circulation import (
    BorrowRequest,
    LoanSummaryView,
    LoanView,
    LoanListView,
)
from src.api.schemas.admin import AddLibrarianRequest, LibrarianView
from src.api.schemas.fine import (
    CalculateFineRequest,
    CalculateFineResponse,
    FineListView,
    FineView,
)
from src.api.schemas.policy import (
    BorrowPolicyView,
    FineRuleView,
    SaveBorrowPolicyRequest,
    SaveFineRuleRequest,
)
from src.api.schemas.reader import ReaderView, RegisterReaderRequest
from src.api.schemas.reservation import ReserveRequest, ReservationView

__all__ = [
    "RegisterReaderRequest",
    "ReaderView",
    "IssueCardRequest",
    "CardView",
    "CreateTitleRequest",
    "TitleView",
    "AddItemRequest",
    "ItemView",
    "TitleSearchResult",
    "TitleListView",
    "BorrowRequest",
    "LoanView",
    "LoanSummaryView",
    "LoanListView",
    "FineView",
    "FineListView",
    "CalculateFineRequest",
    "CalculateFineResponse",
    "SaveBorrowPolicyRequest",
    "BorrowPolicyView",
    "SaveFineRuleRequest",
    "FineRuleView",
    "AddLibrarianRequest",
    "LibrarianView",
    "ReserveRequest",
    "ReservationView",
]
