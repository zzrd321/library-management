# web · 前端工程（组员 C / T29–T31、T32 图表支援、T39）

Vue 3 + Vite + Element Plus + Pinia + Vue Router + Axios。C 的前端任务（T29 / T30 / T31 / T32 支援 / T39）全部完成：脚手架与代理、登录与主布局、通用组件、图表组件、单端口托管。

登录已接真实接口（B 的 T11）：`POST /api/v1/auth/login`、`GET /api/v1/auth/me`、JWT Bearer（HS256，8 小时）。

## 快速开始

```bash
cd web
npm ci              # 按 package-lock.json 安装（本仓库统一用 npm，见文末）
npm run dev         # http://127.0.0.1:5173
npm run build       # 类型检查 + 产物输出到 dist/
npm run typecheck   # 仅类型检查
npm run preview     # 预览构建产物
```

后端需先起在 8000 端口（依赖已装在 `.venv`，MySQL 8.0.35 需已启动）：

```bash
cd ..                                             # 回到 library-management-ai
.venv\Scripts\python.exe -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

打开 `http://127.0.0.1:5173/` 会跳 `/login`。演示账号：`admin/admin123`、`lib01/lib123`、`2024001/123456`（分别对应系统管理员 / 图书管理员 / 读者）。

| 路由 | 说明 |
| --- | --- |
| `/login` | 登录（真实接口，支持 `?redirect=`） |
| `/home` | 工作台落地页（显示当前身份；业务首页由 D 的 T32 替换） |
| `/env-check` | 环境自检（代理与后端探针） |
| `/dev/components` | 组件演示（T31） |
| `/dev/charts` | 图表演示（T32 支援，需馆员/管理员登录） |

## 目录结构

```
web/
├─ src/
│  ├─ api/
│  │  ├─ client.ts          # axios 实例、Bearer 注入、错误归一化、401 回调
│  │  ├─ session.ts         # token / user 的 localStorage 唯一读写入口
│  │  └─ modules/           # 按业务模块拆分的接口函数（auth.ts、stats.ts、system.ts）
│  ├─ components/           # T31 通用组件 + T32 ChartCard：ProTable / QueryForm / StatusTag /
│  │                        #   FormDrawer / ConfirmButton / PageHeader / EmptyState / ChartCard
│  ├─ config/menu.ts        # 侧边栏菜单（路径 + 可见角色 + pending 待交付标记）
│  ├─ constants/
│  │  ├─ status.ts          # 状态枚举 → 中文/颜色，唯一映射来源
│  │  └─ role.ts            # 角色枚举归一化与中文名
│  ├─ utils/
│  │  ├─ format.ts          # 金额/日期格式化，唯一入口
│  │  └─ charts.ts          # ECharts 按需注册 + 三个 option builder
│  ├─ layouts/
│  │  └─ BasicLayout.vue    # T30 主布局：角色菜单 + 顶栏 + 退出
│  ├─ router/index.ts       # 路由表 + 守卫（登录态、角色、redirect）
│  ├─ stores/auth.ts        # token / role / user（登录、refreshMe、logout）
│  ├─ styles/index.css      # 全局变量与 .page / .page-header 等基础样式
│  ├─ views/                # 页面（业务页面由 D 在 T33–T38 交付）
│  │  ├─ LoginView.vue      # 登录（真实接口）
│  │  ├─ HomeView.vue       # 工作台落地页
│  │  ├─ EnvCheckView.vue   # 环境自检（T29 验收页）
│  │  ├─ DevComponentsView.vue  # 组件演示（T31，路由 /dev/components）
│  │  ├─ DevChartsView.vue      # 图表演示（T32 支援，路由 /dev/charts）
│  │  ├─ ForbiddenView.vue  # 403
│  │  └─ NotFoundView.vue   # 404
│  ├─ types/                # env.d.ts、router.d.ts、page.ts、ui.ts 与自动生成的 d.ts
│  ├─ App.vue               # el-config-provider（zh-cn）
│  └─ main.ts               # 装配 Pinia/Router，并注册 401 回调
├─ vite.config.ts
├─ tsconfig.json
├─ package-lock.json        # 依赖锁定（npm ci 用）
└─ package.json
```

## 接口约定（给 D / B 的对接口径）

1. **基址固定 `/api/v1`**（以 B 导出的 `docs/api/openapi.json` 为准）：业务代码一律 `http.get('/readers')`，**禁止写 `http://localhost:8000`**。
   - 开发期：Vite 把 `/api` 原样转发到 `http://127.0.0.1:8000`（**不剥前缀**），另加 `/health` 一条代理给自检页用（见 `vite.config.ts`）。
   - 生产期：FastAPI 同源托管 `dist/` 与 `/api/v1`，路径不变（T39 落地）。
   - 根路径探针用 `httpRoot.get('/health')`，不要用业务 client。
2. **鉴权**：请求拦截器自动加 `Authorization: Bearer <token>`；token 由 `stores/auth.ts` 写入 localStorage。
   - `POST /auth/login {account,password}` → `{token,role,id,name}`；`role ∈ READER|LIBRARIAN|SYSTEM_ADMIN`
   - `GET /auth/me` → 身份全量（读者额外带 `reader_no/card_no/card_status/reader_category`）
   - `POST /auth/logout` → 204（无服务端会话，前端只清本地；**不调用**该接口，避免过期 token 触发 401 跳转）
3. **错误归一化**：`client.ts` 已把后端 `{code, message, details}`、FastAPI 默认 `{detail}`、网络失败统一成 `ApiError`（含 `code`/`status`/`details`），并已弹提示。页面只需 `catch` 后处理业务分支，不要重复弹窗。
4. **401**：清会话 + 跳 `/login`（带 `redirect` 查询参数），并发多请求只跳一次。
5. **角色**：后端返回 `READER/LIBRARIAN/SYSTEM_ADMIN`，前端统一归一为 `Role = 'reader' | 'librarian' | 'admin'`（`constants/role.ts`，唯一映射来源）。
6. **路由元信息**：`meta.public` 免登录、`meta.roles` 限定角色、`meta.title` 拼浏览器标题。守卫在首屏会先用 `GET /auth/me` 校正身份（以库为准）。
7. **新增业务页（给 D）**：在 `router/index.ts` 的 BasicLayout 子路由下注册，声明 `meta.roles`；同时把 `config/menu.ts` 里对应项的 `pending` 去掉（菜单就不再有「待交付」灰标）。

## 版本基线

| 包 | 版本 |
| --- | --- |
| vue | 3.5.x |
| vite | 8.x（Rolldown 版） |
| element-plus | 2.14.x（按需引入 + zh-cn） |
| pinia | 4.x |
| vue-router | 5.x（history 模式） |
| axios | 1.x |
| echarts | 6.x（T32 使用，按需注册） |

## 部署（单端口）

```bash
cd web && npm run build       # 产物 web/dist
cd .. && .venv\Scripts\python.exe -m uvicorn src.serve:app --host 127.0.0.1 --port 8000
```

`src.serve:app` = `src.main:app` + `web/dist` 托管（`/assets` 静态、其余回退 `index.html`、`/api` `/docs` `/health` 不回退）。
开发联调仍用 `npm run dev` + `src.main:app`。
**注意**：演示/答辩要用 `src.serve:app` 起 8000；若用 `src.main:app` 起 8000，`/login`、`/dashboard` 等前端路由会 404。
详见 `docs/team/C-构建与托管说明.md`。

## 依赖安装（统一 npm）

本仓库统一使用 **npm + `package-lock.json`**（Node 自带，无需额外包管理器），`npm ci` 可复现安装。

- 当前开发机的文件沙箱禁止进程打开命名管道，`pnpm install` 会报 `ERR_PNPM_STORE_DIR_OPEN_OPERATION_LOCK`；因此**不要用 pnpm**，请用 npm。
- 脚本命令相应为 `npm run dev` / `npm run build` / `npm run typecheck` / `npm run preview`。
- 如需改用 pnpm：生成并提交 `pnpm-lock.yaml`，同时删除 `package-lock.json`，**不要两套锁并存**。
- 无头浏览器（Edge headless）在受限沙箱内可能起不来，自动化截图/E2E 需在普通环境执行。

## 交接

- **D**：脚手架、`/api/v1` 请求层、通用组件、登录与主布局、角色菜单已全部可用；在 `src/views/` 加页面后按上面第 7 条注册路由并摘掉菜单 `pending` 即可。`auth.user` 里有 `readerNo/cardNo/cardStatus` 等读者字段，个人中心可直接用。
- **E**：`npm run build` 产物在 `web/dist/`，T39 完成后由 FastAPI 单端口托管。E2E 可直接用演示账号登录（`admin/lib01/2024001`）。
