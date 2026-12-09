"""FastAPI 应用入口（表现层装配点）。

依据：specs/07-architecture.md §2.1 / §3.1。装配 8 个业务路由与统一错误处理器。
数据库初始化不在本模块自动执行（避免污染测试与项目根目录），
由 seed 脚本或测试 fixture 显式触发（见 src/infrastructure/seed.py、tests/conftest）。

文档页：/docs 为中文 Swagger UI（本地静态资源 + 界面文案翻译，见 src/api/docs_zh.py），
接口标题、标签与说明亦为中文，便于测试。
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

import swagger_ui_bundle

from src.api.docs_zh import STATIC_DIR as UI_STATIC_DIR
from src.api.docs_zh import render_docs_html
from src.api.error_handlers import register_error_handlers
from src.api.openapi_contract import install_contract_openapi
from src.api.routers import (
    admin_router,
    auth_router,
    card_router,
    catalog_router,
    circulation_router,
    fine_router,
    imports_router,
    items_router,
    policy_router,
    reader_router,
    reservation_router,
    stats_router,
)

# 文档页标签顺序与说明（与各 router 的 tags 名称保持一致）
OPENAPI_TAGS = [
    {"name": "认证", "description": "T11 登录、当前身份与退出（JWT Bearer，HS256，8 小时）"},
    {"name": "读者", "description": "UC-001 注册读者"},
    {"name": "借阅证", "description": "UC-002 办理借阅证（仅系统管理员）"},
    {"name": "图书编目与检索", "description": "UC-006 / UC-008 / UC-010 标题编目、副本登记与图书检索"},
    {"name": "借阅流通", "description": "UC-011 / UC-012 / UC-013 借书、还书与借阅查询"},
    {"name": "预约", "description": "UC-014 预约排队与还书到书分配"},
    {"name": "罚款", "description": "UC-015 超期罚款查询与结算"},
    {"name": "规则维护", "description": "UC-016 借阅规则与罚款规则维护（仅系统管理员）"},
    {"name": "管理员", "description": "UC-004 添加图书管理员（仅系统管理员）"},
    {"name": "系统", "description": "健康检查"},
]

_APP_DESCRIPTION = """
图书管理系统的 REST 接口文档（FastAPI / SQLAlchemy / MySQL 8.0）。

### 鉴权（T11）
先调用 `POST /api/v1/auth/login` 取得 JWT，随请求携带：

```http
Authorization: Bearer <token>
```

| 角色 | 说明 |
| --- | --- |
| `READER` | 读者（证号登录） |
| `LIBRARIAN` | 图书管理员（工号登录） |
| `SYSTEM_ADMIN` | 系统管理员（工号登录） |

`X-User-Id` / `X-Librarian-Id` / `X-Admin-Id` 仅测试环境保留（`AUTH_ALLOW_LEGACY_HEADERS=1`），生产禁用。

### 约定
- 列表统一返回 `{items, total, page, size}`；`page` 从 1 开始，`size` 上限 100。
- 金额对外以「元」为单位，数据库以「分」存储。
- 错误响应统一为 `{ code, message, details }`；请求校验失败为 `400 VALIDATION_FAILED`。
- 借书 / 还书由馆员或系统管理员代理经办，读者不能自行发起。
"""

# openapi_version 说明：本机 FastAPI 构造参数不支持（被忽略），统一在构造后
# 赋值 3.0.2，保证本地打包的 swagger-ui 能渲染 /docs（不影响接口定义与调用）。
app = FastAPI(
    title="图书管理系统 API",
    description=_APP_DESCRIPTION,
    version="0.1.0",
    openapi_tags=OPENAPI_TAGS,
    docs_url=None,
    redoc_url=None,
)
app.openapi_version = "3.0.2"

register_error_handlers(app)
# 契约化 OpenAPI：请求校验失败文档为 400 + ErrorBody（对齐实际行为，见 T10）
install_contract_openapi(app)

# Swagger UI 本地化：官方 /docs 默认从 jsdelivr CDN 加载脚本，国内网络常致页面白屏；
# 改由本机 swagger-ui-bundle 包提供静态资源（2026-10-14 调整，备份见 src/main.py.bak）。
app.mount(
    "/static",
    StaticFiles(directory=swagger_ui_bundle.swagger_ui_path),
    name="static",
)

# 中文界面增强脚本（src/api/static/swagger-zh.js）
app.mount(
    "/ui-assets",
    StaticFiles(directory=str(UI_STATIC_DIR)),
    name="ui-assets",
)


@app.get("/docs", include_in_schema=False)
async def swagger_ui_html(expand: str = "list"):
    """中文 Swagger UI（读取 /openapi.json，不依赖外网 CDN）。

    可选 ``?expand=full`` 一次展开全部接口，便于页面内搜索。
    """
    return render_docs_html(
        app.title,
        app.openapi_url,
        doc_expansion="full" if expand == "full" else "list",
    )


app.include_router(auth_router)
app.include_router(reader_router)
app.include_router(card_router)
app.include_router(catalog_router)
app.include_router(items_router)
app.include_router(circulation_router)
app.include_router(fine_router)
app.include_router(policy_router)
app.include_router(admin_router)
app.include_router(reservation_router)
app.include_router(stats_router)
app.include_router(imports_router)


@app.get("/health", tags=["系统"], summary="健康检查", description="服务存活探针，用于确认服务已启动。")
def health() -> dict[str, str]:
    """健康检查端点（冒烟测试用）。"""
    return {"status": "ok"}
