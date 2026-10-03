"""FastAPI 应用入口（表现层装配点）。

依据：specs/07-architecture.md §2.1 / §3.1。
T-01 仅创建应用与 /health 冒烟端点；路由与应用服务在后续任务装配。

数据库初始化不在本模块自动执行（避免污染测试与项目根目录），
由 seed 脚本或测试 fixture 显式触发（见 src/infrastructure/seed.py、tests/conftest.py）。
"""

from __future__ import annotations

from fastapi import FastAPI

app = FastAPI(title="Library Management AI", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """健康检查端点（冒烟测试用）。"""
    return {"status": "ok"}
