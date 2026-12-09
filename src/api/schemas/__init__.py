"""接口请求/响应 DTO（Pydantic Schema）。

项目约定（T-06）：请求 DTO 枚举字段使用 str，由应用服务层转换为领域枚举；
响应 DTO 枚举字段直接使用领域枚举。理由：14-api-spec §1.3 要求语法错误返回 400，
而 Pydantic 默认对枚举校验返回 422。
"""

from src.api.schemas.card import CardItem, IssueCardRequest, UpdateCardStatusRequest
from src.api.schemas.catalog import (
    AddItemRequest,
    CreateTitleRequest,
    ItemDetail,
    TitleItem,
    UpdateTitleRequest,
)
from src.api.schemas.common import MAX_SIZE, Page, PageQuery, page_params
from src.api.schemas.errors import ErrorBody, ErrorCode
from src.api.schemas.circulation import (
    BorrowRequest,
    BorrowResult,
    LoanItem,
    ReturnRequest,
    ReturnResult,
)
from src.api.schemas.admin import AddAdminRequest, AdminItem
from src.api.schemas.auth import LoginRequest, LoginView, MeView
from src.api.schemas.fine import (
    CalculateFineRequest,
    FineItem,
    FineSummary,
)
from src.api.schemas.policy import (
    BorrowPolicyView,
    FineRuleView,
    SaveBorrowPolicyRequest,
    SaveFineRuleRequest,
)
from src.api.schemas.reader import (
    ActiveLoanView,
    CardBrief,
    ReaderDetail,
    ReaderListItem,
    ReaderView,
    ReaderWorkbenchCard,
    RegisterReaderRequest,
    UpdateReaderRequest,
)
from src.api.schemas.reservation import (
    ReleaseExpiredResult,
    ReservationItem,
    ReserveRequest,
)

__all__ = [
    "LoginRequest",
    "LoginView",
    "MeView",
    "RegisterReaderRequest",
    "ReaderView",
    "ReaderListItem",
    "ReaderDetail",
    "ReaderWorkbenchCard",
    "UpdateReaderRequest",
    "CardBrief",
    "ActiveLoanView",
    "Page",
    "PageQuery",
    "page_params",
    "MAX_SIZE",
    "ErrorBody",
    "ErrorCode",
    "IssueCardRequest",
    "CardItem",
    "UpdateCardStatusRequest",
    "CreateTitleRequest",
    "TitleItem",
    "UpdateTitleRequest",
    "AddItemRequest",
    "ItemDetail",
    "BorrowRequest",
    "BorrowResult",
    "LoanItem",
    "ReturnRequest",
    "ReturnResult",
    "FineItem",
    "FineSummary",
    "CalculateFineRequest",
    "SaveBorrowPolicyRequest",
    "BorrowPolicyView",
    "SaveFineRuleRequest",
    "FineRuleView",
    "AddAdminRequest",
    "AdminItem",
    "ReserveRequest",
    "ReservationItem",
    "ReleaseExpiredResult",
]
