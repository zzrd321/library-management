"""FastAPI 应用入口（表现层装配点）。

依据：specs/07-architecture.md §2.1 / §3.1。装配 reader / card 路由与统一错误处理器。
数据库初始化不在本模块自动执行（避免污染测试与项目根目录），
由 seed 脚本或测试 fixture 显式触发（见 src/infrastructure/seed.py、tests/conftest）。
"""

from __future__ import annotations

from fastapi import FastAPI

from src.api.error_handlers import register_error_handlers
from src.api.routers import (
    admin_router,
    card_router,
    catalog_router,
    circulation_router,
    fine_router,
    policy_router,
    reader_router,
    reservation_router,
)

app = FastAPI(title="Library Management System")

register_error_handlers(app)

app.include_router(reader_router)
app.include_router(card_router)
app.include_router(catalog_router)
app.include_router(circulation_router)
app.include_router(fine_router)
app.include_router(policy_router)
app.include_router(admin_router)
app.include_router(reservation_router)


@app.get("/health")
def health() -> dict[str, str]:
    """健康检查端点（冒烟测试用）。"""
    return {"status": "ok"}
