# C · 构建与托管说明（T39）

| 项 | 内容 |
| --- | --- |
| 交付方 | C（前端基础） |
| 接收方 | **E**（T41 E2E、T47 README/部署）、全组（答辩演示） |
| 对应任务 | T39 构建与托管（前驱 T30、T31；最终验收仍需 D 的 T38 页面全量提交） |
| 状态 | ✅ 已完成（2026-11-29 19:1x 终结复验：20 条前端路由 + API 隔离全部通过） |
| 相关文件 | `src/api/spa.py`、`src/serve.py`、`web/dist/`（构建产物） |

---

## 1. 两条运行方式（别用混）

| 场景 | 前端 | 后端 | 访问 |
| --- | --- | --- | --- |
| **开发联调** | `pnpm dev`（5173，Vite 代理 `/api` 与 `/health`） | `uvicorn src.main:app --port 8000` | `http://127.0.0.1:5173` |
| **生产/演示（单端口）** | `pnpm build` 产物由后端托管 | `uvicorn src.serve:app --port 8000` | `http://127.0.0.1:8000` |

关键点：**`src.main:app` 不含 SPA 托管**，pytest 与开发服务器始终用它，测试结果不受前端产物是否存在影响；只有 `src.serve:app` 额外挂载 `web/dist`。

> ⚠️ 踩坑记录（2026-11-29）：曾用 `src.main:app` 起在 8000 做演示，访问 `/login`、`/dashboard`、`/loans` 全部 404（日志可见）。**演示/答辩/联调统一用 8000 起 `src.serve:app`**；看到前端路由 404 时先确认是不是起错了入口。

## 2. 命令

```bash
# 1) 构建前端（产物 web/dist，含 assets/）
cd web
pnpm build

# 2) 单端口启动（在仓库根目录）
cd ..
.venv\Scripts\python.exe -m uvicorn src.serve:app --host 127.0.0.1 --port 8000
```

> Linux/macOS 用 `.venv/bin/python`。部署可用环境变量覆盖产物目录：
> `WEB_DIST_DIR=/srv/app/dist`（默认取仓库内 `web/dist`）。

## 3. 路由分流规则（`src/api/spa.py`）

| 请求 | 处理 | 说明 |
| --- | --- | --- |
| `/assets/*` | `StaticFiles` | 文件名带 hash，可长缓存 |
| `/`、`/readers`、`/home` … | 回退 `index.html` | 前端 history 路由刷新不 404 |
| `/api/**` | 后端路由 | **绝不回退**，未知路径返回 JSON 404 |
| `/docs`、`/openapi.json`、`/redoc` | 后端 | 中文 Swagger 不受影响 |
| `/health` | 后端 | 探针 |
| `/static/*`、`/ui-assets/*` | 后端静态 | Swagger 本地资源 |
| `dist` 内其他实体文件 | 直接返回 | 路径做了越界校验（禁止 `..` 逃逸） |

SPA 路由注册在 API 路由之后，且保留前缀白名单是硬编码的——**新增后端前缀时必须同步加入 `RESERVED_PREFIXES`**，否则该前缀的未知路径会返回 HTML。

## 4. 实测结果

### 4.1 首轮（2026-11-29 18:5x，D 的 T33–T36 页面）

| 请求 | 结果 |
| --- | --- |
| `GET /` | 200 `text/html` |
| `GET /home`、`GET /readers` | 200 `text/html`（回退成功） |
| `GET /assets/index-*.js` | 200 `application/javascript` |
| `GET /health` | 200 JSON |
| `GET /openapi.json` | 200 JSON |
| `GET /docs` | 200 `text/html` |
| `GET /api/v1/titles`（带 Bearer） | 200 JSON，`total=30` |
| `GET /api/v1/titles`（无 token） | 401 JSON |
| `GET /api/v1/nope` | **404 JSON**（不是 HTML） |
| `GET /home` 响应头 | `Cache-Control: no-cache`（避免用户拿到旧 index） |

### 4.2 终结复验（2026-11-29 19:1x，D 的 T32/T37/T38 全部交付后重新 build）

前端产物 2469 模块；单端口 `src.serve:app` 下 **20 条路由全部 200 且返回 HTML**：

`/`、`/login`、`/home`、`/dashboard`、`/readers`、`/cards`、`/titles`、`/catalog`、
`/circulation`、`/loans`、`/reservations`、`/fines`、`/policies`、`/admins`、`/me`、
`/system`、`/dev/charts`、`/dev/components`、`/env-check`，以及任意深路径 `/some/deep/unknown`。

| 附加检查 | 结果 |
| --- | --- |
| `index.html` 内引用的入口 JS | 200 `application/javascript`（247 KB） |
| 入口 CSS | 200 `text/css` |
| `/health` | 200 `{"status":"ok"}` |
| `/api/v1/does-not-exist` | **404**（未被 SPA 吞掉） |
| 携带 Bearer 调 `/api/v1/stats/overview` | 200 `readers=50 items=100 loans=20` |

## 5. 交接

- **E（T41 E2E）**：可以对着 `http://127.0.0.1:8000`（单端口）跑，或对 5173 开发服务器跑；两者行为一致（`/api/v1` 前缀相同）。建议用单端口，最接近交付形态。
- **E（T47 README/部署）**：直接引用本文件的第 2、3 节；T39 前驱 T38 完成后，C 会重新构建并更新第 4 节结果。
- **D**：新增页面无需改托管代码，`pnpm build` 后自动进入产物；只有新增后端路由前缀时才需要动 `RESERVED_PREFIXES`。

## 6. 已知限制

1. `web/dist` 缺失时 `mount_spa` 返回 `False`，服务只提供 API（不报错）——部署脚本应先用 `/` 是否返回 HTML 做自检。
2. 本机沙箱无法启动无头浏览器，浏览器端渲染未做自动化验证（已用 HTTP 层与构建验证替代）。
3. `pnpm build` 与 `pnpm dev` 同时运行会争写 `src/types/components.d.ts`（unplugin 生成文件），构建前先停 dev server。
