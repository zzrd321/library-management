"""单端口生产入口（T39）：前端 ``web/dist`` + 后端 API 共用同一个 FastAPI app。

启动（需先 ``cd web && pnpm build``）::

    .venv\\Scripts\\python.exe -m uvicorn src.serve:app --host 127.0.0.1 --port 8000

与 ``src.main:app`` 的区别：只多了一步 SPA 挂载。
- 开发联调仍用 ``src.main:app`` + Vite（5173 代理 /api 与 /health），不受前端产物影响；
- pytest 也始终导入 ``src.main:app``，不会因为 dist 是否存在而改变行为。

前端产物缺失时 ``mount_spa`` 返回 False，服务照常只提供 API（不会崩）。
"""

from __future__ import annotations

from src.api.spa import mount_spa
from src.main import app

#: 是否成功挂载前端；部署脚本/README 可用它做自检
SPA_MOUNTED: bool = mount_spa(app)
