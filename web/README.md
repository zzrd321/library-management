# web · 前端工程（组员 C / T29–T31、T32 图表支援、T39）

Vue 3 + Vite + Element Plus + Pinia + Vue Router + Axios。当前状态为 **T29 完成**：脚手架、代理、路由骨架、请求层、中文环境、构建链路已就绪；登录页（T30）、通用组件（T31）、图表组件（T32）、FastAPI 托管（T39）尚未开始。

## 快速开始

```bash
cd web
pnpm install        # 受限沙箱环境见文末「已知环境限制」
pnpm dev            # http://127.0.0.1:5173
pnpm build          # 类型检查 + 产物输出到 dist/
pnpm typecheck      # 仅类型检查
pnpm preview        # 预览构建产物
```

后端需先起在 8000 端口：

```bash
cd ..                                   # 回到 library-management-ai
python -m uvicorn src.main:app --port 8000
```

打开 `http://127.0.0.1:5173/` 是「环境自检」页，用来确认代理链路：页面上的「后端响应」应为 `正常 · ok`。

## 目录结构

```
web/
├─ src/
│  ├─ api/
│  │  ├─ client.ts          # axios 实例、Bearer 注入、错误归一化、401/403 统一处理
│  │  ├─ session.ts         # token / user 的 localStorage 唯一读写入口
│  │  └─ modules/           # 按业务模块拆分的接口函数（system.ts 已有 /health）
│  ├─ components/           # T31 通用组件：ProTable / QueryForm / StatusTag / FormDrawer /
│  │                        #   ConfirmButton / PageHeader / EmptyState（+ types.ts）
│  ├─ constants/status.ts   # 状态枚举 → 中文/颜色，唯一映射来源
│  ├─ utils/format.ts       # 金额/日期格式化，唯一入口
│  ├─ layouts/              # T30 BasicLayout（待建）
│  ├─ router/index.ts       # 路由表 + 守卫骨架
│  ├─ stores/auth.ts        # token / role / user
│  ├─ styles/index.css      # 全局变量与 .page / .page-header 等基础样式
│  ├─ views/                # 页面（业务页面由 D 在 T33–T38 交付）
│  │  ├─ EnvCheckView.vue   # 环境自检（T29 验收页）
│  │  ├─ DevComponentsView.vue  # 组件演示（T31，路由 /dev/components）
│  │  ├─ LoginView.vue      # 登录占位，T30 实现
│  │  ├─ ForbiddenView.vue  # 403
│  │  └─ NotFoundView.vue   # 404
│  ├─ types/                # env.d.ts、router.d.ts，以及 unplugin 自动生成的 d.ts
│  ├─ App.vue               # el-config-provider（zh-cn）
│  └─ main.ts
├─ vite.config.ts
├─ tsconfig.json
├─ pnpm-workspace.yaml      # verifyDepsBeforeRun: false（脚本前不触发重装校验）
└─ package.json
```

## 接口约定（给 D / B 的对接口径）

1. **基址固定 `/api/v1`**（以 B 导出的 `docs/api/openapi.json` 为准）：业务代码一律 `http.get('/readers')`，**禁止写 `http://localhost:8000`**。
   - 开发期：Vite 把 `/api` 原样转发到 `http://127.0.0.1:8000`（**不剥前缀**），另加 `/health` 一条代理给自检页用（见 `vite.config.ts`）。
   - 生产期：FastAPI 同源托管 `dist/` 与 `/api/v1`，路径不变（T39 落地）。
   - 根路径探针用 `httpRoot.get('/health')`，不要用业务 client。
2. **鉴权**：请求拦截器自动加 `Authorization: Bearer <token>`；token 由 `stores/auth.ts` 写入。
3. **错误归一化**：`client.ts` 已把后端 `{code, message, details}`、FastAPI 默认 `{detail}`、网络失败统一成 `ApiError`（含 `code`/`status`/`details`），并已弹提示。页面只需 `catch` 后处理业务分支，不要重复弹窗。
4. **401**：清会话 + 跳 `/login`（带 `redirect` 查询参数），并发多请求只跳一次。
5. **角色**：`Role = 'reader' | 'librarian' | 'admin'`，`stores/auth.ts` 里做别名归一并告警未知值。后端 T11 冻结后如有变化，只改该文件。
6. **路由元信息**：`meta.public` 免登录、`meta.roles` 限定角色、`meta.title` 拼浏览器标题。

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

## 已知环境限制（本机沙箱）

当前开发机的文件沙箱禁止进程打开命名管道，导致：

- `pnpm install` / `pnpm add` 报 `ERR_PNPM_STORE_DIR_OPEN_OPERATION_LOCK`（store 操作锁无法建立）。**改用 `npm install` 安装依赖**，仓库里因此提交的是 `package-lock.json` 而不是 `pnpm-lock.yaml`。
- `pnpm dev` / `pnpm run build` 等脚本执行不受影响。
- 无头浏览器（Edge headless）同样起不来，自动化截图/E2E 需在普通环境或后续 CI 上做。

在上述限制的机器上：`npm install` → `pnpm dev` 可正常工作。正常环境请优先 `pnpm install` 并补一份 `pnpm-lock.yaml`。

## 交接

- **D**：脚手架、`/api/v1` 请求层、`.page` 等基础样式、403/404 已可用，可直接在 `src/views/` 下加业务页面；T31 组件与 T30 布局随后补齐。
- **E**：`pnpm build` 产物在 `web/dist/`，T39 完成后由 FastAPI 单端口托管。
