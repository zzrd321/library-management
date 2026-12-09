# Library Management AI

基于 **FastAPI / SQLAlchemy / MySQL 8.0** 的图书管理系统，作为「AI 时代软件设计与体系结构」课程实验的示范项目。

## 1. 项目简介

- **一句话定位**：用 Spec-Driven（规格驱动）+ Agent 辅助实现的图书管理系统，覆盖完整的借还、预约、罚款与权限管理闭环。
- **项目定位**：本课程实验的示例工程，演示如何以 `specs/` 基线规格为唯一事实来源，由编码 Agent（CodeBuddy）按任务清单（`specs/16-tasks.md` 的 T-01~T-13）逐件实现并逐件审查提交。
- **覆盖范围**：读者注册、借阅证管理、图书编目、图书借阅、归还、预约、超期罚款、规则维护、权限控制。

## 2. 技术栈

| 类别 | 选型 |
| --- | --- |
| 语言 | Python 3.10+ |
| Web 框架 | FastAPI（路由即 Controller，Pydantic 校验） |
| ORM | SQLAlchemy 2.x（声明式 `Base`、状态条件更新） |
| 数据库 | MySQL 8.0.35（InnoDB / utf8mb4_0900_ai_ci） |
| DTO | Pydantic v2 |
| 测试 | pytest 9 + httpx（接口测试用 `TestClient`；依赖见 `requirements-dev.txt`） |
| UML | PlantUML（文本化用例图 / 类图 / 包图 / 顺序图） |
| 编码 Agent | CodeBuddy（IDE 内置 AI 编码助手） |

## 3. 架构说明

采用**分层架构 + MVC**（详见 `specs/07-architecture.md`、`specs/08-package-diagram.puml`）。

### 3.1 分层与 MVC 映射

```
Test(单测/集成/接口)
  └─ Presentation  FastAPI Router / DTO（MVC 的 V + C）
       └─ Application Service   用例编排、事务边界、权限校验
            └─ Domain           Entity / Value Object / Policy / Domain Service（MVC 的 M）
                 └─ Infrastructure   Repository 实现 / ORM / DB / Clock
```

| MVC 角色 | 本系统承载者 |
| --- | --- |
| Model | `domain/`（实体、值对象、策略、领域服务）+ `application/`（用例模型） |
| View | 接口响应 DTO（`api/schemas/`，Pydantic） |
| Controller | `api/routers/*.py`：参数校验、鉴权入口、调用单一应用服务方法、序列化响应 |

依赖方向强制单向（NFR-001）：Presentation → Application → Domain ← Infrastructure；`domain/` 不 import `fastapi`/`sqlalchemy`。

### 3.2 业务规则落点（constitution 第 5 条）

所有业务规则在领域层，不得写在 Controller / DTO / ORM / 基础设施层：

- **借阅额度与期限** `BorrowPolicy`（策略，`domain/policy/`）
- **罚款日单价与封顶** `FineRule` + `FineCalculator`（策略 + 纯函数领域服务）
- **借阅资格判定** `LendingEligibility`（纯函数领域服务，BR-002/005/012）
- **预约 FIFO 与保留期** `ReservationQueue`（纯函数领域服务，BR-008/009/010/011）
- **状态机** `LibraryItem` / `BorrowCard` / `Reservation` 实体的 `mark_*` / `is_*` 方法（BR-006/012/010）
- **逻辑删除** 各实体 `deleted` 字段 + Repository 过滤（BR-014）

### 3.3 权限控制（BR-016、constitution 第 6 条）

- 三角色 `READER` / `LIBRARIAN` / `SYSTEM_ADMIN`；账号 + 口令（bcrypt）登录，签发 JWT（HS256，8 小时），请求带 `Authorization: Bearer <token>`。
- 旧 `X-User-Id` / `X-Librarian-Id` / `X-Admin-Id` 仅保留为测试环境兼容通道（`AUTH_ALLOW_LEGACY_HEADERS=1`），生产应关闭。
- **权限判定在应用服务层**（`require_role(...)` + 数据归属校验 `resource.reader_id == operator_id`），不依赖前端隐藏。

### 3.4 事务与并发（BR-015、NFR-004）

- **一个应用服务方法 = 一个事务**（Unit of Work）；Repository 不 `commit`/`rollback`。
- 借书、还书（含罚款生成与到书分配）等关键用例以单事务保证原子性，任一步失败整体回滚。
- 同一副本借出采用**状态条件更新**（`try_mark_borrowed`：`UPDATE ... WHERE status='AVAILABLE'`），并发下仅一个成功，另一个抛 `ConcurrencyConflictError`。

### 3.5 设计模式

Strategy（`BorrowPolicy`/`FineRule`）、Factory（`ReaderFactory`/`LibraryItemFactory`）、Repository（抽象接口在 `domain/`，实现在 `infrastructure/`）、Service Layer（应用服务）、DTO、MVC、State（状态机）、Value Object（`Money`/`Barcode`/`ISBN`/`ReaderNumber`/`BorrowPeriod`）、依赖注入（FastAPI `Depends`）。

## 4. 目录结构

```
library-management-ai/
├── specs/                      # 规格与模型（baseline，实现阶段禁止修改）
│   ├── 00-project-brief.md        项目简介
│   ├── 01-clarifying-questions.md 澄清问题与裁决
│   ├── 02-requirements.md         需求规格（FR-/NFR-）
│   ├── 03-use-cases.md            用例文本（UC-001~016）
│   ├── 04-use-case-model.puml/.png/.svg   用例图
│   ├── 05-domain-model.md         领域模型
│   ├── 06-domain-class-diagram.puml/.png  类图
│   ├── 07-architecture.md         架构说明
│   ├── 08-package-diagram.puml/.png/.svg  包图
│   ├── 09-design-model.md         详细设计（逐用例设计 + 模式落点）
│   ├── 10-sequence-borrow-book.puml       借书顺序图
│   ├── 11-sequence-return-book.puml       还书顺序图
│   ├── 12-sequence-reserve-book.puml      预约顺序图
│   ├── 13-database-design.md       数据库设计（14 张表 + 生成列实现的 3 条部分唯一索引）
│   ├── 14-api-spec.md              API 规格（REST）
│   ├── 15-test-plan.md             测试计划（TC-001~018）
│   ├── 16-tasks.md                 任务分解（T-01~T-13）
│   ├── 17-risk-analysis.md         风险分析
│   ├── 18-review-checklist.md      审查清单
│   ├── 19-ai-usage-log.md          AI 使用日志
│   └── constitution.md             章程（开发约束，第 1~8 条）
├── src/
│   ├── main.py                FastAPI 装配 + GET /health（不自动建库）
│   ├── api/                   表现层（Controller）
│   │   ├── routers/           8 个路由模块（reader/card/catalog/circulation/reservation/fine/policy/admin）
│   │   ├── schemas/           Pydantic DTO（请求/响应）
│   │   ├── dependencies.py    身份解析与权限依赖（get_operator/require_role）
│   │   └── error_handlers.py  异常 → 统一响应体映射
│   ├── application/           应用服务层（事务边界 + 权限校验）
│   │   ├── reader_service.py / card_service.py / catalog_service.py
│   │   ├── circulation_service.py / reservation_service.py / fine_service.py
│   │   ├── admin_service.py / policy_service.py
│   │   └── errors.py          PermissionDeniedError（独立异常）
│   ├── domain/                领域层（业务规则，不依赖框架）
│   │   ├── common/            Money/Barcode/ISBN/ReaderNumber/BorrowPeriod/枚举/异常
│   │   ├── model/             Reader/BorrowCard/BookTitle/LibraryItem/Loan/Reservation/FineRecord/Librarian/SystemAdmin
│   │   ├── policy/            BorrowPolicy / FineRule（策略）
│   │   ├── service/           FineCalculator / LendingEligibility / ReservationQueue（纯函数领域服务）
│   │   ├── repository/        9+1 个 Repository 抽象接口
│   │   └── factory.py         ReaderFactory / LibraryItemFactory
│   └── infrastructure/        基础设施层（持久化）
│       ├── db.py / clock.py / seed.py
│       ├── orm_models/        14 张表 ORM 定义
│       ├── mappers/           ORM ↔ 领域 双向映射（8 个）
│       └── repositories/      仓储实现（9+1 个）
├── tests/
│   ├── conftest.py            MySQL 测试库 + FixedClock 注入
│   ├── api/                   /health 冒烟
│   ├── unit/domain/           领域层单测（common/model/factory/policy/service/repository）
│   └── integration/           api/（端到端）、repositories/、infrastructure/
├── pyproject.toml
├── requirements.txt
└── README.md
```

> 新增目录：`web/`（Vue 3 前端）、`db/mysql/`（全部 SQL 脚本）、`scripts/`（初始化/ER/导出）、`docs/api/`（契约与 OpenAPI）；上图为底座初始结构。

## 5. 启动方式

### 5.1 准备数据库（MySQL 8.0.35）

```bash
# 1) 建库 + 建三账号（需要 root；库名 library_ms / library_ms_test）
mysql -u root -p < db/mysql/00_create_db.sql

# 2) 建表 + 视图/函数/触发器/过程/事件/权限（按序执行）
.venv\Scripts\python.exe scripts/init_db.py          # 00→01→02…08，可选 --seed
#   等价于手工：
#   mysql -u root -p library_ms < db/mysql/01_schema.sql
#   mysql -u root -p library_ms < db/mysql/07_seed.sql

# 3) 看一眼种子规模（应为 50 读者 / 30 标题 / 100 副本 / 80 借阅 / 20 在借）
mysql -u lib_app -p library_ms -e "SELECT (SELECT COUNT(*) FROM readers) r, (SELECT COUNT(*) FROM loans WHERE status='ACTIVE') active;"
```

> 连接参数走环境变量（`DB_HOST` / `DB_PORT` / `DB_NAME` / `DB_USER` / `DB_PASSWORD`），**不要把口令写进仓库**；`.env` 已在 `.gitignore` 中，启动时由 `src/config.py` 自动加载（复制 `.env.example` 即可）。
> `scripts/init_db.py` 有库名前缀白名单，指到非 `library_ms*` 会直接拒绝。
> 本节命令以 Windows 为例；**Linux/macOS 把 `.venv\Scripts\python.exe` 换成 `.venv/bin/python`**，路径分隔符改用 `/`。

### 5.2 开发联调（两个进程）

```bash
# 后端（不含前端托管）
.venv\Scripts\python.exe -m uvicorn src.main:app --reload --port 8000
# 前端（Vite，/api 与 /health 代理到 8000）
cd web && npm install && npm run dev     # 打开 http://127.0.0.1:5173
```

### 5.3 演示/交付（单端口）

```bash
cd web && npm run build && cd ..          # 产物 web/dist
.venv\Scripts\python.exe -m uvicorn src.serve:app --host 127.0.0.1 --port 8000
# 打开 http://127.0.0.1:8000
```

> **必须用 `src.serve:app`**：`src.main:app` 不含 SPA 托管，直接访问 `/dashboard` 会返回 JSON 404。
> 产物目录可用 `WEB_DIST_DIR` 覆盖；`dist` 缺失时 SPA 挂载会安静跳过（只提供 API）。

### 5.4 健康检查与冒烟

```bash
curl http://127.0.0.1:8000/health          # {"status":"ok"}
curl http://127.0.0.1:8000/openapi.json -o nul   # 42 条路径
curl -X POST http://127.0.0.1:8000/api/v1/auth/login -H "Content-Type: application/json" -d '{"account":"lib01","password":"lib123"}'
```

## 6. 测试方式

采用三层测试（详见 `specs/15-test-plan.md`、`specs/07-architecture.md` §2.5）：

- **单元测试** `tests/unit/domain/`：额度/期限、罚款计算与封顶、预约 FIFO 与保留期、状态机、值对象与枚举。
- **集成测试** `tests/integration/`：Repository + **真实 MySQL 测试库 `library_ms_test`**、事务回滚、并发借书冲突、逻辑删除后历史可查、API 端到端。
- **接口冒烟** `tests/api/`：`/health`。

```bash
pytest -v        # 全量运行（需 MySQL 测试库 library_ms_test）
pytest tests/unit            # 仅领域层单测
pytest tests/integration/api # 仅 API 集成测试
```

> **无 MySQL 的机器**（新同学、换机自检）：只跑领域层单测即可，不连库、约 1 秒：
> `pytest tests/unit -q`（本机 117 passed）。集成/接口测试必须能连到 `library_ms_test*`，否则会在 fixture 阶段报错。

当前全量 **453 项，453 passed / 0 failed（2026-11-29 收尾实测，363.85s）**。历史口径：T09 迁移后 298、E 增补后 326、B 增补后 386；最终以本次 453 为准。

**测试库隔离**：`tests/conftest.py` 启动时断言 `SELECT DATABASE()` 必须以 `library_ms_test` 开头，并逐例 `TRUNCATE` 14 张表；并行开发时可用 `TEST_DB_NAME=library_ms_test_a` 各用各库。**禁止指向开发库 `library_ms`**。

```bash
pytest -q                                   # 全量
pytest tests/integration/api -q             # 仅 API 层
pytest tests/integration/api/test_t40_acceptance.py -q   # E 的接口验收（25 条）
pytest tests/integration/api/test_t42_concurrency.py -q  # E 的并发（3 条）
```

**E2E（浏览器主流程）**：见 `tests/e2e/README.md`。本机用 Edge + CDP（非 Playwright，网络受限），
`node tests/e2e/e2e_flow.mjs`，16 条断言、连续 3 轮全绿，记录见 `docs/qa/05-E2E执行记录.md`。

## 7. 核心用例

| 用例 | 说明 | 关键模块 |
| --- | --- | --- |
| UC-001 注册读者账号 | 创建读者（学号/工号唯一键） | ReaderService |
| UC-002 办理借阅证 | 仅 `SYSTEM_ADMIN`，一人一有效证（BR-001） | CardService |
| UC-004 添加图书管理员 | 仅 `SYSTEM_ADMIN`，staff_no 唯一 | AdminService |
| UC-006 添加图书标题 | `LIBRARIAN`/`SYSTEM_ADMIN` 编目 | CatalogService |
| UC-008 添加馆藏副本 | 条码全局唯一、初始 `AVAILABLE` | CatalogService |
| UC-010 查询图书 | 模糊/精确检索，统计可借副本数 | CatalogService |
| UC-011 办理借书 | 资格校验 → 创建 Loan → 副本置 `BORROWED`（状态条件更新） | CirculationService + LendingEligibility |
| UC-012 办理还书 | 记录归还 → 超期罚款 → 到书分配（BR-009/010） | CirculationService + FineCalculator + ReservationQueue |
| UC-013 查询借阅信息 | 本人 / 馆员查指定读者，含在借与历史 | CirculationService |
| UC-014 预约图书 | FIFO 排队、上限 3、重复预约拦截 | ReservationService + ReservationQueue |
| UC-015 查询/结算超期罚款 | 仅 `LIBRARIAN`/`SYSTEM_ADMIN`，未超期返回 204 | FineService |
| UC-016 维护借阅/罚款规则 | 仅 `SYSTEM_ADMIN`，元↔分仅 Controller 转换 | PolicyService |

> 借书 / 还书由 `LIBRARIAN` 或 `SYSTEM_ADMIN` 代理经办，读者不得自行发起（FR-011/012）。

## 8. API 接口

- 基础前缀 `/api/v1`；认证用 JWT Bearer（`POST /api/v1/auth/login`）；统一错误体 `{code, message, details}`。
- 共 **42 条路径**，完整清单与字段见 `docs/api/T10-接口契约-v1.md` 与 `docs/api/openapi.json`；服务启动后 `/docs` 可交互调试。

| 模块 | 代表接口 | 说明 |
| --- | --- | --- |
| 认证 | `/auth/login`、`/auth/me`、`/auth/logout` | JWT + bcrypt |
| 读者 | `/readers` | 列表、详情、编辑、逻辑删除 |
| 借阅证 | `/cards` | 办证、状态变更、注销 |
| 图书/副本 | `/titles`、`/items` | 编目、剔旧、按条码查 |
| 借阅 | `/loans`、`/loans/{id}/return` | 借还、借阅查询 |
| 预约 | `/reservations`、`/reservations/release-expired` | FIFO、取消、过期释放 |
| 罚款 | `/fines`、`/fines/{id}/pay` | 计算、列表、缴纳 |
| 规则/管理员 | `/policies/*`、`/admins` | 仅 `SYSTEM_ADMIN` |
| 统计 | `/stats/*` | 看板数据 |
| 导入导出 | `/admin/import/*`、`/export/*` | CSV |
| 系统 | `/health` | 健康检查 |

> 所有删除均为逻辑删除（204）；物理删除仅由 DBA 执行。

## 9. UML 文档说明

`specs/` 下以 PlantUML（`.puml`）文本化维护模型，配套 `.png`/`.svg` 为渲染产物：

| 文件 | 类型 | 说明 |
| --- | --- | --- |
| `04-use-case-model.puml` | 用例图 | 参与者与 UC-001~016 关系 |
| `06-domain-class-diagram.puml` | 类图 | 领域实体、值对象、策略、Repository 接口 |
| `08-package-diagram.puml` | 包图 | 分层包与依赖方向（NFR-001） |
| `10-sequence-borrow-book.puml` | 顺序图 | UC-011 借书正常/异常流程与事务边界 |
| `11-sequence-return-book.puml` | 顺序图 | UC-012 还书 + 到书分配 + 罚款 |
| `12-sequence-reserve-book.puml` | 顺序图 | UC-014 预约 FIFO 与校验分支 |

设计模型细化为逐用例文本（`specs/09-design-model.md`）。

## 10. 开发规范与 Agent 使用说明

- **章程约束**（`specs/constitution.md`）：第 4 条分层与单向依赖；第 5 条业务规则不得写在 Controller；第 6 条权限控制在应用服务层；第 7 条三层测试与核心用例覆盖；第 8 条一制品一 commit、范围收敛。
- **Spec-Driven 流程**：`specs/**` 在实现阶段冻结为 baseline（打标签 `experiment1-specs-baseline-v1`），实现只改动 `src/` 与 `tests/`，不修改基线规格；发现规格与代码不一致时以「代码回归 specs」方式修正（如 T-09 修正 `library_items.status` CHECK 约束），而非改写 baseline。
- **任务清单** `specs/16-tasks.md`（T-01~T-13）：每任务含目标 / 允许修改文件 / 验收标准 / 建议测试。
- **Agent 使用记录** `specs/19-ai-usage-log.md`：记录每次 Agent 操作、人类审查意见与处置（截至本 README 撰写共 48 次使用；审查结论由人类填写，Agent 不代笔）。
- **核心原则**：事务边界在应用服务层；元↔分金额换算仅在 Controller；领域层不依赖 Web 框架，可脱离框架单测；数据库不在 `main.py` 自动建库。

## 11. 遗留问题

以下问题已知，供实验报告「遗留问题」章节如实记录：

1. **统计接口预估罚款占位**：`/stats/overdue` 的 `estimated_fine` 恒为 0.0（BUG-002），看板已按「0 显示 —」降级；不影响借还、罚款主流程。
2. **事件可见性**：`lib_app` 无 EVENT 权限，`information_schema.EVENTS` 不可见，需 root 复核（`event_scheduler=ON`，行为上已实测生效）。
3. **死锁映射未做端到端**：1213/1205 → 503 有单测，但无法在不注入锁的情况下稳定复现。
4. **界面细节走查**：空态/加载态/错误态、表单校验、分页默认值等 4 条 UI 用例待走查。
5. **演示库数值漂移**：联调后借阅数 87（文档口径 80）；已备份至 `backup/db-20261129-1955/`，答辩前可用 `init_db.py --seed` 复位。
6. **预约取书全链路**未做 E2E 自动化，仅有人工验证。
7. **BUG-001**：`specs/12-sequence-reserve-book.puml` 语法错误（P2，文档类），不影响系统运行。

## 12. 参考文献

- **项目规格体系**（本仓库 `specs/`）：`02-requirements` / `03-use-cases` / `05-domain-model` / `07-architecture` / `09-design-model` / `13-database-design` / `14-api-spec` / `15-test-plan` / `16-tasks` / `constitution`。
- **UML 模型**：`specs/04` `06` `08` `10`~`12`（PlantUML）。
- **官方文档**：
  - FastAPI — <https://fastapi.tiangolo.com/>
  - SQLAlchemy 2.x — <https://docs.sqlalchemy.org/>
  - Pydantic v2 — <https://docs.pydantic.dev/>
  - PlantUML — <https://plantuml.com/>
  - pytest — <https://docs.pytest.org/>

## 13. 部署与验收（新机器复现，T47）

> 目标：拿到仓库与 MySQL 8.0.35 的机器，按本节可从零跑到「页面能开、能借能还」。

### 13.1 环境要求

| 项 | 版本/要求 |
| --- | --- |
| 操作系统 | Windows 10/11（演示机）或 Linux |
| MySQL | 8.0.35，InnoDB，`utf8mb4`；需 root 建库建号；`event_scheduler=ON`（T26 事件需要，拿不到 root 时降级为手动触发） |
| Python | 3.10+（本机 3.12；`.venv` 需按 §13.2 重建，**不要拷贝旧环境**） |
| Node | ≥20.19（Vite 8 要求；本机 24.x）+ npm（随 Node 自带） |
| 端口 | 8000（单端口）/ 5173（开发前端） |

### 13.2 五步部署

```bash
# 0) 建虚拟环境（换机后必做；不要拷贝旧 .venv）
python -m venv .venv
.venv\Scripts\python.exe -m pip install -U pip

# 1) 依赖（运行时 + 测试/画图工具）
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
cd web && npm ci && cd ..

# 2) 环境变量（不要提交到仓库）
#    DB_HOST/DB_PORT/DB_NAME/DB_USER/DB_PASSWORD  JWT_SECRET  WEB_DIST_DIR(可选)  TEST_DB_NAME(可选)

# 3) 建库 + 初始化（含种子）
mysql -u root -p < db/mysql/00_create_db.sql
.venv\Scripts\python.exe scripts/init_db.py --seed

# 4) 构建前端
cd web && npm run build && cd ..

# 5) 单端口启动
.venv\Scripts\python.exe -m uvicorn src.serve:app --host 127.0.0.1 --port 8000
```

### 13.3 验收清单（逐条打勾）

- [ ] `GET /health` → `{"status":"ok"}`
- [ ] `GET /` → 200 且 `Content-Type: text/html`（不是 JSON）
- [ ] `GET /dashboard` → 200 HTML（SPA 回退生效，刷新任意前端路由不 404）
- [ ] `GET /api/v1/does-not-exist` → **404 JSON**（SPA 未吞掉 API）
- [ ] `GET /docs` → 中文 Swagger 正常
- [ ] 三角色登录：`admin/admin123`、`lib01/lib123`、`2024001/123456` → 均返回 token，角色正确
- [ ] 借还工作台：输证号 → 出读者卡；输条码 → 出副本卡；借出成功；归还成功
- [ ] 读者访问 `/policies` → 被拦截（403 页或跳转）
- [ ] `pytest -q` 全绿
- [ ] `node tests/e2e/e2e_flow.mjs` 退出码 0

### 13.4 常见问题

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 页面全是 JSON `{"code":"NOT_FOUND"}` | 用了 `src.main:app` 启动，未挂载 SPA | 改 `src.serve:app`，并确认 `web/dist/index.html` 存在 |
| `Table 'library_ms.readers' doesn't exist` | 只建库没建表 | 跑 `scripts/init_db.py` |
| 登录 500，日志 `cryptography` 缺失 | MySQL 8 默认 `caching_sha2_password` | `pip install cryptography` |
| 中文乱码 | 连接串缺 `?charset=utf8mb4` | 用 `src.config.build_url` 拼连接串 |
| `pytest` 报「必须连接 library_ms_test*」 | `TEST_DB_NAME`/`TEST_DATABASE_URL` 指到了开发库 | 改回 `library_ms_test` 或建 `library_ms_test_xx` |
| 事件不执行 | `event_scheduler=OFF` | root 执行 `SET GLOBAL event_scheduler=ON`，或改用 `POST /api/v1/reservations/release-expired` 手动释放 |

## 14. 可移植性与环境边界

| 项 | 支持范围 | 说明 |
| --- | --- | --- |
| 操作系统 | Windows 10/11、Linux、macOS | 源码统一用 `pathlib`/相对路径；E2E 需本机有 Chromium 内核浏览器，ER 图需中文字体 |
| Python | 3.10+（实测 3.12） | 依赖锁在 `requirements.txt` / `requirements-dev.txt`；换机重建 `.venv`，不要拷贝 |
| 数据库 | **仅 MySQL 8.0.x** | DDL 使用生成列、`utf8mb4_0900_ai_ci` 与 EVENT；不支持 MariaDB / MySQL 5.7 / PostgreSQL |
| Node | ≥20.19（Vite 8 要求） | 锁文件 `web/package-lock.json`；部署用 `npm ci` |
| 配置 | `.env` 自动加载 / 环境变量 | 见 `.env.example`；`APP_ENV=prod` 时缺少 `JWT_SECRET` 会拒绝启动 |
| 演示 | `web/dist` 已构建 | 只演示可不装 Node；需要重新构建时再装 Node ≥20.19 |

**换机最小步骤**：`git clone` → `python -m venv .venv` → `pip install -r requirements-dev.txt` → 按 §5.1 建库 → `uvicorn src.serve:app` → `pytest tests/unit` 与 `GET /health` 自检。跨数据库移植不在本项目范围内（见上表“仅 MySQL 8.0.x”）。

## 15. 换机移植

完整步骤、数据搬迁与故障排查见 [`docs/portability.md`](docs/portability.md)。三条硬约束：

1. **不要拷贝 `.venv/` 和 `web/node_modules/`**：前者写死了构建机的 Python 路径，后者含平台相关二进制；到新机重建。
2. **先建 MySQL 8 库并初始化，再启动**：`mysql -u root -p < db/mysql/00_create_db.sql` → `python scripts/init_db.py --db library_ms --seed`。
3. **生产必须 `APP_ENV=prod` + 新 `JWT_SECRET`**，并替换 `00_create_db.sql` 与 `.env` 中的默认口令。
