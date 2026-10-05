# Library Management AI

基于 **FastAPI / SQLAlchemy / SQLite** 的图书管理系统，作为「AI 时代软件设计与体系结构」课程实验的示范项目。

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
| 数据库 | SQLite（WAL 模式 + 外键约束） |
| DTO | Pydantic v2 |
| 测试 | pytest 8 + httpx（接口测试用 `TestClient`） |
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

- 三角色 `READER` / `LIBRARIAN` / `SYSTEM_ADMIN`；本迭代不实现真实认证。
- 操作人身份由请求头表达：`X-User-Id`（读者）、`X-Librarian-Id`（馆员）、`X-Admin-Id`（系统管理员），至多携带其一，多身份 → `400 AMBIGUOUS_IDENTITY`。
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
│   ├── 13-database-design.md       数据库设计（11 张表 + 3 条部分唯一索引）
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
│       ├── orm_models/        11 张表 ORM 定义
│       ├── mappers/           ORM ↔ 领域 双向映射（8 个）
│       └── repositories/      仓储实现（9+1 个）
├── tests/
│   ├── conftest.py            隔离内存库 + FixedClock 注入
│   ├── api/                   /health 冒烟
│   ├── unit/domain/           领域层单测（common/model/factory/policy/service/repository）
│   └── integration/           api/（端到端）、repositories/、infrastructure/
├── pyproject.toml
├── requirements.txt
└── README.md
```

## 5. 启动方式

```bash
# 1. 安装依赖（可编辑模式）
pip install -e .

# 2. 初始化数据库并写入默认种子数据（幂等：借阅规则 5 条 + 罚款规则 5 条）
python -m src.infrastructure.seed
# 成功输出：Seed data loaded successfully.

# 3. 启动服务
uvicorn src.main:app --reload

# 4. 健康检查
curl http://127.0.0.1:8000/health
# → {"status": "ok"}
```

> 数据库文件 `library.db`（SQLite）由 `seed` 命令显式创建，不在 `src/main.py` 自动建库；测试由 fixture 使用独立内存库，不污染开发库。

## 6. 测试方式

采用三层测试（详见 `specs/15-test-plan.md`、`specs/07-architecture.md` §2.5）：

- **单元测试** `tests/unit/domain/`：额度/期限、罚款计算与封顶、预约 FIFO 与保留期、状态机、值对象与枚举。
- **集成测试** `tests/integration/`：Repository + 真实 SQLite、事务回滚、并发借书冲突、逻辑删除后历史可查、API 端到端。
- **接口冒烟** `tests/api/`：`/health`。

```bash
pytest -v        # 全量运行
pytest tests/unit            # 仅领域层单测
pytest tests/integration/api # 仅 API 集成测试
```

当前全量 **257 passed**（覆盖 `specs/15-test-plan.md` 的 TC-001~TC-018）。实现阶段禁止修改 baseline `specs/**`。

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

## 8. 核心 API 接口清单

基础前缀 `/api/v1`。鉴权头：`X-User-Id` / `X-Librarian-Id` / `X-Admin-Id`（至多其一）。统一错误响应体 `{ "code", "message", "details" }`；状态码映射：`400 VALIDATION_FAILED`、`403 PERMISSION_DENIED`、`404 NOT_FOUND`、`409 BUSINESS_RULE_VIOLATION` / `CONCURRENCY_CONFLICT`、`500 RULE_NOT_CONFIGURED` / `INTERNAL_ERROR`（详见 `specs/14-api-spec.md`）。

| # | 方法 / 路径 | 权限 | 用例 |
| --- | --- | --- | --- |
| 1 | `POST /api/v1/readers` | 无（注册前无角色） | UC-001 |
| 2 | `POST /api/v1/cards` | `SYSTEM_ADMIN` | UC-002 |
| 3 | `GET /api/v1/titles` | `READER`/`LIBRARIAN`/`SYSTEM_ADMIN` | UC-010 |
| 4 | `POST /api/v1/titles` | `LIBRARIAN`/`SYSTEM_ADMIN` | UC-006 |
| 5 | `POST /api/v1/titles/{title_id}/items` | `LIBRARIAN`/`SYSTEM_ADMIN` | UC-008 |
| 6 | `POST /api/v1/loans` | `LIBRARIAN`/`SYSTEM_ADMIN`（读者不得自借） | UC-011 |
| 7 | `POST /api/v1/loans/{loan_id}/return` | `LIBRARIAN`/`SYSTEM_ADMIN` | UC-012 |
| 8 | `GET /api/v1/loans/readers/me/loans` | `READER`（本人） | UC-013 |
| 9 | `GET /api/v1/loans` | `LIBRARIAN`/`SYSTEM_ADMIN`（可指定 reader_id） | UC-013 |
| 10 | `POST /api/v1/reservations` | `READER`（本人）/`LIBRARIAN`/`SYSTEM_ADMIN` | UC-014 |
| 11 | `GET /api/v1/fines` | `LIBRARIAN`/`SYSTEM_ADMIN` | UC-015 |
| 12 | `POST /api/v1/fines/calculate` | `LIBRARIAN`/`SYSTEM_ADMIN` | UC-015 |
| 13 | `PUT /api/v1/policies/borrow-rules` | `SYSTEM_ADMIN` | UC-016 |
| 14 | `PUT /api/v1/policies/fine-rules` | `SYSTEM_ADMIN` | UC-016 |
| 15 | `POST /api/v1/admins` | `SYSTEM_ADMIN` | UC-004 |

> 删除类接口（FR-003/005/007/009）本迭代未实现，后续补充。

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

1. **BR-010 触发入口缺失**：`ReservationQueue.release_expired`（保留期超时释放）已实现，并有单测 + 持久化集成测试（`tests/integration/repositories/test_reservation_release.py`）覆盖，但 `src/` 中**尚无调用入口**，`specs/14-api-spec.md` 也未定义该端点。当前保留期超时只能由外部定时/手动触发，系统未自动接线。
2. **TC-001 / TC-002 层级偏离**：测试计划（`specs/15-test-plan.md` §3）将「注册读者成功」「办证成功」归为**单元测试层**（纯 domain + mock Repository），实际以 **API 集成端到端**覆盖，比计划更完整但偏离类型汇总认定（属有意层级提升，非遗漏）。
3. **`fine_records.created_at` 列长不一致**：`infrastructure/orm_models` 中 `fine_records.created_at` 为 `String(10)`，而 `book_titles`/`loans`/`reservations` 的 `created_at` 为 `String(19)`（`specs/13-database-design.md` 与 `07-architecture.md` §5.3 约定统一口径）。当前不影响功能，建议后续统一。
4. **删除类接口未实现**：FR-003/005/007/009（读者、借阅证、标题、副本的删除）本迭代未实现，测试待后续补充。

## 12. 参考文献

- **项目规格体系**（本仓库 `specs/`）：`02-requirements` / `03-use-cases` / `05-domain-model` / `07-architecture` / `09-design-model` / `13-database-design` / `14-api-spec` / `15-test-plan` / `16-tasks` / `constitution`。
- **UML 模型**：`specs/04` `06` `08` `10`~`12`（PlantUML）。
- **官方文档**：
  - FastAPI — <https://fastapi.tiangolo.com/>
  - SQLAlchemy 2.x — <https://docs.sqlalchemy.org/>
  - Pydantic v2 — <https://docs.pydantic.dev/>
  - PlantUML — <https://plantuml.com/>
  - pytest — <https://docs.pytest.org/>
