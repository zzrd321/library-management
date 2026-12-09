"""各业务模块的 FastAPI 路由。

依据：specs/09-design-model.md §1.1（模块与路由前缀）。
"""

from src.api.routers.admin import router as admin_router
from src.api.routers.auth import router as auth_router
from src.api.routers.card import router as card_router
from src.api.routers.catalog import router as catalog_router
from src.api.routers.circulation import router as circulation_router
from src.api.routers.fine import router as fine_router
from src.api.routers.imports import router as imports_router
from src.api.routers.items import router as items_router
from src.api.routers.policy import router as policy_router
from src.api.routers.reader import router as reader_router
from src.api.routers.reservation import router as reservation_router
from src.api.routers.stats import router as stats_router

__all__ = [
    "auth_router",
    "reader_router",
    "card_router",
    "catalog_router",
    "items_router",
    "circulation_router",
    "fine_router",
    "imports_router",
    "policy_router",
    "admin_router",
    "reservation_router",
    "stats_router",
]
