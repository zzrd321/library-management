"""SPA 托管（T39）：把 ``web/dist`` 挂进 FastAPI，单端口同时提供前端与 API。

依据：团队任务文档 T39「``pnpm build``；FastAPI 挂载 ``/assets`` + SPA fallback」；
协作规则「SPA fallback 不能吞掉 API：``/{path:path}`` 必须排除 ``/api``、``/docs``、
``/openapi.json``、``/health``，且注册在 API 路由之后」。

三条硬约束：
1. ``/assets`` 走 StaticFiles（文件名带 hash，缓存友好）；
2. 其余非保留路径回退 ``index.html``，保证前端 history 路由刷新不 404；
3. 保留前缀（api/docs/redoc/openapi.json/health/static/ui-assets）**绝不回退**，
   否则未知 API 路径会返回 HTML，E2E/测试拿到的是页面而不是 JSON 404。
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

#: 这些前缀永远交给后端处理，不做 SPA 回退
RESERVED_PREFIXES = frozenset(
    {"api", "docs", "redoc", "openapi.json", "health", "static", "ui-assets"}
)


def default_dist_dir() -> Path:
    """默认取仓库内 ``web/dist``；可用环境变量 ``WEB_DIST_DIR`` 覆盖（部署时用）。"""
    env = os.getenv("WEB_DIST_DIR")
    if env:
        return Path(env).expanduser().resolve()
    return Path(__file__).resolve().parents[2] / "web" / "dist"


def _is_reserved(full_path: str) -> bool:
    first_segment = full_path.split("/", 1)[0]
    return first_segment in RESERVED_PREFIXES


def mount_spa(app: FastAPI, dist_dir: Path | None = None) -> bool:
    """把前端产物挂到 app 上；产物不存在时安静跳过并返回 False。

    返回 False 是预期场景：开发/测试环境常常没有 ``pnpm build``，
    此时不影响 API 与 pytest（它们始终用 ``src.main:app``）。
    """
    directory = (dist_dir or default_dist_dir()).resolve()
    index_file = directory / "index.html"
    if not index_file.is_file():
        return False

    assets_dir = directory / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="spa-assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str) -> FileResponse:  # noqa: D401
        if _is_reserved(full_path):
            raise HTTPException(status_code=404, detail="Not Found")

        # 允许直接访问 dist 里的实体文件（favicon 等），但禁止越出 dist 目录
        if full_path:
            candidate = (directory / full_path).resolve()
            if candidate.is_file() and directory in candidate.parents:
                return FileResponse(candidate)

        return FileResponse(index_file, headers={"Cache-Control": "no-cache"})

    return True
