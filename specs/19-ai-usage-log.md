# AI 使用日志（AI Usage Log）

> 用途：记录本项目中使用 Agent 的每一次操作过程，满足 `specs/constitution.md` 第 2.3 条的可追溯要求。
> 工具说明：本项目中实际使用的工具为 **CodeBuddy（IDE 内置 AI 编码助手）**。
> 记录原则：如实记录 Agent 的修改、人类审查发现的问题与处置结果；审查结果不得由 Agent 代笔。

---

## 第 1 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

项目初始化

### 输入 Prompt 摘要

创建 `library-management-ai` 项目目录与 `specs/` 子目录，创建 21 个规格文件（编号 00–19 及 `constitution.md`），执行 `git init`、`git add .`、首次提交。

### Agent 修改文件

- specs/00-project-brief.md（创建空文件）
- specs/01-clarifying-questions.md（创建空文件）
- specs/02-requirements.md（创建空文件）
- specs/03-use-cases.md（创建空文件）
- specs/04-use-case-model.puml（创建空文件）
- specs/05-domain-model.md（创建空文件）
- specs/06-domain-class-diagram.puml（创建空文件）
- specs/07-architecture.md（创建空文件）
- specs/08-package-diagram.puml（创建空文件）
- specs/09-design-model.md（创建空文件）
- specs/10-sequence-borrow-book.puml（创建空文件）
- specs/11-sequence-return-book.puml（创建空文件）
- specs/12-sequence-reserve-book.puml（创建空文件）
- specs/13-database-design.md（创建空文件）
- specs/14-api-spec.md（创建空文件）
- specs/15-test-plan.md（创建空文件）
- specs/16-tasks.md（创建空文件）
- specs/17-risk-analysis.md（创建空文件）
- specs/18-review-checklist.md（创建空文件）
- specs/19-ai-usage-log.md（创建空文件）
- specs/constitution.md（创建空文件）

### 输出摘要

建立项目骨架：目录、21 个空规格文件、Git 仓库初始化。首次 `git commit` 因未配置提交身份失败，Agent 未擅自修改 git config，而是提示用户自行配置。

### 人工审查结果

人类确认目录与文件清单无误，自行完成全局 git 身份配置后要求 Agent 重试提交。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

commit message：`init AI-era library management experiment`

---

## 第 2 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

需求分析（文档提交）

### 输入 Prompt 摘要

用户已完成 `specs/00-project-brief.md` 的内容撰写，要求执行 `git add` 与 `git commit` 提交该文件。

### Agent 修改文件

- specs/00-project-brief.md（仅执行暂存与提交，未修改内容）

### 输出摘要

将人类撰写的 66 行项目简介入库。Agent 本轮未生成任何内容，只执行 Git 操作。

### 人工审查结果

内容由人类撰写，Agent 未参与生成，无需审查纠正。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

commit message：`add project brief`

---

## 第 3 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

需求分析

### 输入 Prompt 摘要

阅读 `specs/00-project-brief.md`，暂不生成正式需求，仅提出澄清问题：覆盖参与者、用例、业务规则、借阅规则、罚款规则、预约规则、权限、数据、架构、测试与教学复杂度；问题数 20–30 个，按类别组织；写入 `specs/01-clarifying-questions.md`；文末预留「人类回答」区域；不修改其他文件。

### Agent 修改文件

- specs/01-clarifying-questions.md

### 输出摘要

Agent 首版生成 53 个问题，超出 20–30 的约束，随即自查并重写；最终版本为 30 个问题，按 11 个类别（A 参与者、B 用例、C 图书与馆藏、D 借阅规则、E 罚款规则、F 预约规则、G 权限、H 数据、I 架构与选型、J 测试、K 教学复杂度与交付）组织，文末提供 30 行 `TBD` 回答表格与补充说明区。

### 人工审查结果

人类逐条回答全部 30 个问题并将文件顶部状态改为「已回答」，未提出对问题本身的修正意见。关键裁决包括：三固定角色与 Reader 子类型设计、借阅额度与期限矩阵、按日固定单价与 50 元封顶、预约 FIFO 与 3 天保留期、分层架构与 REST API 形态、核心用例四项的自动化测试要求。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

commit message：`answer clarifying questions`

---

## 第 4 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

需求分析（项目章程）

### 输入 Prompt 摘要

基于 `00-project-brief.md` 与 `01-clarifying-questions.md` 生成 `specs/constitution.md`：约束 Agent 生成 Specs、UML、代码与测试的行为；强调 UML-as-Spec（必须 PlantUML 或 Mermaid 文本格式）、人工审查、Baseline 后不得擅改、分层架构与 MVC、业务规则不得写在 Controller、权限控制、核心用例自动化测试；只修改该文件。

### Agent 修改文件

- specs/constitution.md

### 输出摘要

生成 11 条章程：术语定义、UML-as-Spec、人工审查与留痕、Specs 基线变更流程（五步）、四层架构与依赖方向、业务规则归属领域层、三角色权限控制、核心用例三层测试、交付节奏与 commit 粒度、9 项禁止事项、违反处理；附变更记录表。

### 人工审查结果

人类审查通过并提交，未提出修正意见。章程中约定的技术选型、删除策略等未定事项留由后续需求文档裁决。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

commit message：`add development constitution`

---

## 第 5 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

需求分析

### 输入 Prompt 摘要

基于 `00-project-brief.md`、`01-clarifying-questions.md`、`constitution.md` 生成 `specs/02-requirements.md`：正式需求规格格式，含项目目标、参与者、功能需求、非功能需求、业务规则；功能需求编号 FR-001…FR-016（按指定清单）、业务规则编号 BR-001…；每条功能需求须有可验证验收标准；不含 Project Brief 明确暂不实现的功能；不确定点写入「待确认问题」；只修改该文件。

### Agent 修改文件

- specs/02-requirements.md

### 输出摘要

生成 SRS v1：项目目标 G-1～G-5；范围外清单 OOS-1～OOS-14；参与者与读者分类；FR-001～FR-016（每条含允许角色、前置条件、基本流程、异常流程、Given/When/Then 验收标准、关联规则）；BR-001～BR-017；NFR-001～NFR-012；待确认问题 Q1～Q12；需求→规则追溯矩阵。

### 人工审查结果

提交前未经完整人工审查（文档状态为「待审查」即入库），后续由审查意见驱动修正，见第 6、7 次使用。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

commit message：`generate requirements spec`

---

## 第 6 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

需求分析（审查意见修订）

### 输入 Prompt 摘要

根据人工审查意见修订 `specs/02-requirements.md`：FR-011/FR-012 允许角色删除「读者本人发起」，仅保留 `LIBRARIAN`（经办）与 `SYSTEM_ADMIN`，并同步调整前置条件与异常流程；Q7 裁决为不新增「标记罚款已缴」需求，在 FR-015 与 BR-013 中说明仅记录 `UNPAID`、`PAID` 留作扩展；Q1–Q6、Q8–Q12 的默认假设更新为最终决定（学号/工号唯一键、在途业务拒绝删除、保留历史不交接、不允许重复预约、读者主动查询不通知、自然日不顺延、技术栈选择 Python 3.10+ + FastAPI + SQLAlchemy + SQLite、规则仅对未来借阅生效、不实现主动取消）；文档状态改为「已审查待修订」。

### Agent 修改文件

- specs/02-requirements.md

### 输出摘要

版本升至 v1.1、状态改为「已审查待修订」；FR-011/FR-012 全面改为管理员代理经办口径（含新增越权与缺参验收标准、借阅与归还记录关联经办管理员）；FR-001/FR-004 引入学号/工号业务唯一键；FR-003/FR-007/FR-009 固化「存在在途业务拒绝删除」；FR-005 明确保留历史不交接；FR-014 落实 Q6/Q8/Q12；FR-015、BR-013 落实 Q7；FR-016 落实 Q11；NFR-005 落实 Q10 技术栈；§7 改为「需求裁决记录」并新增 §7.1 借阅与归还经办角色裁决。

### 人工审查结果

审查发现的偏差：Agent 初版误将借阅与归还设定为「读者本人可发起」，与实验指导书「借阅和归还由图书管理员代理完成」冲突，已修正。其余为 Q1–Q12 的正式裁决，Agent 已逐条落地。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

commit message：`generate requirements spec`（与第 5 次使用合并为同一提交，因修订发生在需求文档首次入库之前）

---

## 第 7 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

需求分析（审查意见修订）

### 输入 Prompt 摘要

修订 `specs/02-requirements.md`：修正 BR-016 权限矩阵内部矛盾，将「FR-010/011/012/013/014 为 READER（本人）、LIBRARIAN、SYSTEM_ADMIN」改为「FR-010/013/014 为 READER（本人）、LIBRARIAN、SYSTEM_ADMIN；FR-011/012 为 LIBRARIAN 与 SYSTEM_ADMIN」，确保与 FR-011/012/013/014 的允许角色一致；同步检查 §8 追溯矩阵中 FR-011、FR-012 关联业务规则的逻辑自洽性。

### Agent 修改文件

- specs/02-requirements.md

### 输出摘要

修正 BR-016 用例—角色矩阵并补入 §7.1 引用；§8 追溯矩阵及 §4 各需求末尾「关联规则」同步更新：FR-011 增补 BR-017（应还日期按自然日计算），FR-012 增补 BR-016（经办角色权限判定）与 BR-017。

### 人工审查结果

审查发现 Agent 在第 6 次修订中只改了 FR 层的角色，遗漏了 BR-016 权限矩阵的同步，导致规则层与需求层矛盾；本次修正后 BR-016 与 FR-010～FR-014 的允许角色逐项一致。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

commit message：`generate requirements spec`（与第 5 次使用合并为同一提交，因修订发生在需求文档首次入库之前）

---

## 第 8 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

UML建模（用例规格）

### 输入 Prompt 摘要

根据 `specs/02-requirements.md` 生成 `specs/03-use-cases.md`：识别所有参与者与核心用例；每个用例含用例编号、名称、主要参与者、次要参与者、前置条件、后置条件、基本事件流、备选事件流、异常事件流、关联需求编号；重点详述办理借书、办理还书、预约图书、办理借阅证、计算超期罚款；只修改该文件。

### Agent 修改文件

- specs/03-use-cases.md

### 输出摘要

生成用例规格 v1：参与者（Reader 含 Student/Teacher 子类型、Librarian、SystemAdmin）与参与者—用例总览矩阵；核心用例识别（UC-011 办理借书、UC-012 办理还书、UC-014 预约图书、UC-015 计算超期罚款）；UC-001～UC-016 完整十要素描述，其中五个重点用例补充「业务规则」与「关键验收点」；用例间关系（include / extend / precede）；用例 → 需求 → 业务规则追溯矩阵。

### 人工审查结果

人类审查通过，并提出两项需裁决的疑问：
1. UC-002 备选流 2a（旧证注销后可重新核发）为 Agent 对 BR-001 的推断，需求文档未直接写明；
2. UC-015 与 UC-012 的 include 关系是否允许 UC-015 独立启动（FR-015 允许角色含 `LIBRARIAN`、`SYSTEM_ADMIN`）。

两项均在第 9 次使用中由人类裁决后修订。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

commit message：`generate use case texts`

---

## 第 9 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

UML建模（用例规格修订）

### 输入 Prompt 摘要

根据人工审查意见修订 `specs/03-use-cases.md`：疑问 1 裁决为保留 UC-002 备选流 2a，并补充「注销后重新办证允许直接重新核发新证，无需特殊审批，但仅限无在途业务（未还图书、有效预约）的情况」；疑问 2 裁决为修改 UC-015 与 UC-012 的关系——UC-015 主要参与者改为系统（由 UC-012 内部触发）+ Librarian + SystemAdmin，基本事件流增加独立启动分支（按读者标识或借阅记录标识计算逾期天数并生成/查询罚款记录），§4 include 关系补充 UC-015 可独立启动说明，关键验收点补充「管理员可独立触发罚款计算并查询结果」。

### Agent 修改文件

- specs/03-use-cases.md

### 输出摘要

UC-002 备选流 2a 保留并追加「无在途业务」限定；UC-015 重写参与者、前置条件（双路径）、后置条件、基本事件流步骤 1（1a 由 UC-012 触发 / 1b 独立启动）、异常事件流（双路径回滚语义 + 越权 + 标识无效）；新增两条独立启动相关验收点；§4 include 关系补充说明；UC-015 业务规则与 §5 追溯矩阵增补 BR-016。

### 人工审查结果

人类已审查完成并要求提交。审查确认：UC-002 重新办证限定与 Q2 裁决口径一致；UC-015 独立启动分支与 FR-015 允许角色一致，且不影响 UC-012 的 include 语义。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

commit message：`generate use case texts`（与第 8 次使用合并为同一提交，因修订发生在用例文档首次入库之前）

---

## 第 10 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

UML建模（用例图）

### 输入 Prompt 摘要

根据 `specs/03-use-cases.md` 生成 PlantUML 用例图，写入 `specs/04-use-case-model.puml`：使用 `@startuml` / `@enduml`；参与者至少含 Reader、Student、Teacher、Librarian、SystemAdmin；Student 与 Teacher 泛化自 Reader；用例至少含注册账号、查询图书、预约图书、查询借阅信息、办理借书、办理还书、办理借阅证、添加图书、删除图书、维护规则；准确表达 include、extend 与泛化关系；只修改该文件。

### Agent 修改文件

- specs/04-use-case-model.puml

### 输出摘要

生成文本化用例图：5 个参与者（Reader 为父类型，Student/Teacher 泛化自 Reader）；16 个用例按四个包分组（账户与办证管理、馆藏与图书管理、读者自助服务、借还与罚款业务）；关系含 UC-012 include UC-015、UC-012 extend 预约分配副本、UC-014 extend 预约超时释放；注释说明借还由管理员代理经办、UC-015 可独立启动、无外部系统参与者等约定。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

图形渲染校验通过：使用插件自带 plantuml.jar 本地渲染 `04-use-case-model.puml`，无语法错误，成功生成 SVG 与 PNG；人工查看渲染结果确认参与者泛化、include/extend 关系与四个用例包均正确表达。

### Git 提交

已提交：commit `49a454b` — generate use case diagram

---

## 第 11 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

UML建模（领域模型）

### 输入 Prompt 摘要

根据 `specs/02-requirements.md` 与 `specs/03-use-cases.md` 生成 `specs/05-domain-model.md`：识别核心领域类；每个类含类名、职责、关键属性、关键方法或行为、约束、与其他类的关系；必须考虑 Reader / StudentReader / TeacherReader 与 LibraryItem / Book / Magazine / Thesis 的继承或分类关系；必须包含 BorrowCard、Loan、Reservation、BorrowPolicy、FineRule、FineRecord；说明哪些类属于实体、值对象、服务或策略；只修改该文件。

### Agent 修改文件

- specs/05-domain-model.md

### 输出摘要

生成领域模型 v1：按构造型分类（实体 14 个、值对象与枚举 14 个、策略对象 2 个、领域服务 3 个、仓储接口 9 个）；18 个领域元素逐条给出职责、属性、行为、约束与关系；读者与借出物两组继承关系的设计理由（子类用 `allowed_categories()` 约束分类、额度仍由 BorrowPolicy 决定；中文/外文以 `Language` 属性而非继承表达）；聚合与一致性边界（BookTitle 聚合含副本与预约队列）；四个关键状态机（副本、借阅证、预约、罚款）；领域类 → 业务规则 → 需求追溯矩阵。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

已提交：commit `85eb826` — generate domain model

---

## 第 12 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

UML建模（领域模型修订）

### 输入 Prompt 摘要

根据人工审查意见修订 `specs/05-domain-model.md`：在 §5 聚合与一致性边界表格中将 BorrowCard 明确为 Reader 聚合内元素，并在表格下方补充「BorrowCard 与 Reader 为一对一强关联且状态联动，将其归入 Reader 聚合可确保跨实体状态（如读者注销时借阅证同步失效）在同事务内完成，简化事务边界」的说明；在 §3.15、§3.16、§3.17 三个领域服务的职责描述中各增加一句「该领域服务承担跨实体的业务规则，将规则从实体中抽离可满足 constitution.md 的可测试性要求（NFR-002），且避免 Loan / BookTitle 实体膨胀」。

### Agent 修改文件

- specs/05-domain-model.md

### 输出摘要

Reader 聚合行的一致性需求明确为「一对一强关联且状态联动（注销后不可借）」，并新增 BorrowCard 归属说明段落；FineCalculator、ReservationQueue、LendingEligibility 三条职责描述分别补入领域服务抽取理由（对应避免 Loan、BookTitle 实体膨胀）。

### 人工审查结果

审查确认两项裁决：BorrowCard 归入 Reader 聚合（不拆为独立聚合）；三个领域服务保留（不合并回实体）。Agent 已逐条落地，未新增其他改动。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

已提交：与第 11 次使用合并为同一提交，commit `85eb826` — generate domain model

---

## 第 13 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

UML建模（领域类图）

### 输入 Prompt 摘要

根据 `specs/05-domain-model.md` 生成 PlantUML 领域类图，写入 `specs/06-domain-class-diagram.puml`：使用 `@startuml` / `@enduml`；表达类、属性、核心方法；表达继承、关联、聚合或组合；Reader 与 StudentReader/TeacherReader、LibraryItem 与 Book/Magazine/Thesis、Reader 与 BorrowCard/Loan/Reservation 的关系清晰；BorrowPolicy 和 FineRule 的作用清晰；不加入 Controller、Repository、DTO 等设计类。

### Agent 修改文件

- specs/06-domain-class-diagram.puml

### 输出摘要

生成文本化领域类图：6 个包（值对象与枚举、读者与账户、馆藏与副本、借还与预约、规则策略与罚款、领域服务）；18 个领域元素含属性与核心方法；泛化关系（Reader←Student/TeacherReader，LibraryItem←Book/Magazine/Thesis）；组合关系（Reader*BorrowCard、BookTitle*LibraryItem、BookTitle*Reservation）；关联（Reader-Loan/Reservation/FineRecord、LibraryItem-Loan、Loan-FineRecord、Librarian-Loan）；依赖（实体指向 BorrowPolicy/FineRule，领域服务指向被操作实体）；聚合根、状态机与策略默认值注释；明确标注不含 Controller/Repository/DTO。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

图形渲染校验通过：使用插件自带 plantuml.jar 本地渲染，无语法错误，成功生成 PNG（482 KB）；人工查看渲染结果确认泛化、组合、关联与依赖关系均正确表达。

### Git 提交

已提交：commit `dbbb283` — generate domain class diagram

---

## 第 14 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

架构设计

### 输入 Prompt 摘要

根据 `specs/02-requirements.md`、`specs/05-domain-model.md`、`specs/constitution.md` 生成 `specs/07-architecture.md`：采用分层架构与 MVC；至少包含 Presentation/Controller、Application Service、Domain、Infrastructure/Persistence、Test 五层；说明每层职责；说明 reader、card、catalog、circulation、reservation、fine、admin 七个模块；说明权限控制、异常处理、事务边界、业务规则落点；说明设计模式（Strategy、Factory、Repository、Service Layer、DTO、MVC）；只修改该文件。

### Agent 修改文件

- specs/07-architecture.md

### 输出摘要

生成架构说明 v1：五层架构总览与依赖方向表、MVC 角色映射；五层职责与目录结构建议；七个模块与领域对象/应用服务/路由前缀对照表；权限控制策略（三角色静态判定、用例—角色矩阵、数据归属校验）；异常处理策略（领域异常层次、分层处理约定、状态码与错误码映射表）；事务边界（一应用服务方法一事务、各用例原子操作、状态条件更新与乐观锁并发控制）；业务规则落点表（BR-001～BR-017 → 领域类，并列出禁止落点）；设计模式表（Strategy、Factory、Repository、Service Layer、DTO、MVC 及 State/Value Object/DI）；办理借书流程示例；与需求和章程的追溯表。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

已提交：commit `62289ab` — generate architecture spec

---

## 第 15 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

架构设计（包图）

### 输入 Prompt 摘要

根据 `specs/07-architecture.md` 生成 PlantUML 包图，写入 `specs/08-package-diagram.puml`：表达分层架构；表达 presentation、application、domain、infrastructure、dto、test 主要包；表达 reader、card、catalog、circulation、reservation、fine、admin 七个模块包；表达依赖方向；体现 Controller 不得直接依赖 Repository、Infrastructure 可实现 Repository 接口；不修改其他文件。

### Agent 修改文件

- specs/08-package-diagram.puml

### 输出摘要

生成文本化包图：分层架构包（test / presentation / application / domain / infrastructure，各层内含子包，dto 以 schemas 与 application.dto 体现）；业务模块包（reader、card、catalog、circulation、reservation、fine、admin）及各模块跨层构件说明注释；层间依赖虚线（自上而下，test 依赖全部层）；关键约束注释（Controller 禁止依赖 Repository、Repository 抽象接口由 infrastructure 实现、业务规则落点、依赖方向总则）。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

图形渲染校验通过：使用插件自带 plantuml.jar 本地渲染，无语法错误，成功生成 PNG（264 KB）；人工查看渲染结果确认分层包、模块包与依赖方向均正确表达。

### Git 提交

已提交：commit `35bfb4b` — generate package diagram

---

## 第 16 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

架构设计（数据库设计）

### 输入 Prompt 摘要

根据 `specs/05-domain-model.md` 与 `specs/07-architecture.md` 生成 `specs/13-database-design.md`：找出需要持久化的领域类并转换为关系模型；每张表列出表名、字段名、类型、是否为空、主键、外键、唯一约束、默认值、说明；必须包含 readers、borrow_cards、librarians、system_admins、book_titles、library_items、loans、reservations、borrow_policies、fine_rules、fine_records；说明索引设计；说明领域继承到关系数据库的映射策略；只修改该文件。

### Agent 修改文件

- specs/13-database-design.md

### 输出摘要

生成数据库设计 v1：持久化领域类清单（值对象内嵌为列、领域服务不持久化）；11 张表的完整字段定义（金额以分存储、日期 ISO-8601 文本、枚举加 CHECK、逻辑删除与乐观锁 version 列）；表关系汇总与外键行为（一律 RESTRICT，因全局逻辑删除）；索引设计表（含三条 SQLite 部分唯一索引：一人一有效证、同一副本一条 ACTIVE 借阅、防重复有效预约）；关键约束 DDL 示例与状态条件更新示例；继承映射策略对比（STI / JTI / TPC）并选定单表继承，给出两组继承层次的判别列与子类专属列及选择理由；映射职责由 Infrastructure Mapper + Factory 承担；表 → 领域类 → 业务规则追溯表。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

已提交：commit `ffcecc4` — generate database design

---

## 第 17 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

架构设计（数据库设计修订）

### 输入 Prompt 摘要

根据人工审查意见修订 `specs/13-database-design.md`：FR-011/012 允许 SYSTEM_ADMIN 经办借还，故 `loans.operator_id` 不能单一外键指向 `librarians.id`——将其外键列改为「无外键（逻辑引用）」并补充说明「具体关联表由 operator_role 决定，SQLite 不支持多态外键，由应用层保证引用完整性」；同步修正 §3 表关系汇总中 librarians → loans 为逻辑关联；版本改为 v1（已审查）。

### Agent 修改文件

- specs/13-database-design.md

### 输出摘要

§2.7 `operator_id` 外键列改为「无外键（逻辑引用）」，说明补入多态引用规则与应用层保证引用完整性的理由；§3 表关系汇总中 librarians → loans 改为逻辑关联（`operator_id` + `operator_role = 'LIBRARIAN'`），并新增 system_admins → loans 逻辑关联行；§3 外键行为说明补充多态引用不建物理外键；文档版本改为 v1（已审查）。

### 人工审查结果

审查发现 Agent 初版把经办人限定为 `librarians` 单一外键，与 FR-011/012 允许 SYSTEM_ADMIN 经办冲突；修订后与需求一致。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

已提交：与第 16 次使用合并为同一提交，commit `ffcecc4` — generate database design

---

## 第 18 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

架构设计（风险分析与审查清单）

### 输入 Prompt 摘要

根据当前所有 specs 生成 `specs/17-risk-analysis.md` 与 `specs/18-review-checklist.md`：风险分析覆盖需求风险、建模风险、架构风险、数据库风险、权限风险、Agent 使用风险；审查清单覆盖需求规格、用例文本、用例图、领域模型、类图、架构设计、包图、数据库设计；每个审查项必须可人工判断；不修改其他文件。

### Agent 修改文件

- specs/17-risk-analysis.md
- specs/18-review-checklist.md

### 输出摘要

风险分析 v1：六类风险共 37 条（需求 7、建模 7、架构 7、数据库 7、权限 5、Agent 使用 7），每条含触发条件、概率、影响、缓解措施、责任人；风险汇总按重大/中等/低三级排序；记录已发生的 6 类问题（含两次「改一处忘同步」）作为同类制品警示；遗留待确认项 4 条。
审查清单 v1：八类制品共 93 个可人工判断的检查项（需求 11、用例文本 10、用例图 10、领域模型 11、类图 10、架构 14、包图 9、数据库 12），每项带判定依据与通过/不通过/不适用勾选；新增跨制品一致性检查（权限口径、借还经办角色、模型三方一致的 ★ 关键项 6 条）；附审查记录表。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

已提交：commit `821e8d5` — generate risk analysis and review checklist

---

## 第 19 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

架构设计（审查结果回填）

### 输入 Prompt 摘要

人工审查完成文件 17 与 18 后回填结果：`17-risk-analysis.md` 全部风险责任人改为「周子睿」、版本改为「已审查」；`18-review-checklist.md` 每个审查项判定为通过，审查记录中审查日期填 2026.9.20、审查人填周子睿，剩余三项（关键项结果、不通过项与处置、结论）由 Agent 完成；不修改其他文件。

### Agent 修改文件

- specs/17-risk-analysis.md
- specs/18-review-checklist.md

### 输出摘要

17：40 处责任人 `TBD` 替换为「周子睿」（覆盖六类风险 37 条及遗留项），版本改为 v1（已审查）；同步修正两处过时表述（责任人说明段、O-04 遗留项描述）。
18：93 个审查项全部勾选「通过」（不通过/不适用保持未勾选）；§10 审查记录 8 行填为：审查日期 2026.9.20、审查人 周子睿、关键项结果「全部通过（含全部 ★ 关键项）」、不通过项与处置「无」、结论「通过，可提交与基线化」。

### 人工审查结果

人类审查完成并要求回填；Agent 另发现并修正 17 中两处因责任人已指定而过时的表述，已在汇报中说明，如不认可可回退。18 文档头版本未改动（人类未要求），需确认是否同步改为「已审查」。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

已提交：commit `0b956ee` — fill review results for risk analysis and checklist

---

## 第 20 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

架构设计（基线化）

### 输入 Prompt 摘要

执行 `git add specs`、`git commit -m "baseline experiment 1 architecture specs"`、`git tag experiment1-specs-baseline-v1`，将当前 specs 冻结为基线。

### Agent 修改文件

- specs/（仅执行暂存、提交与打标签，未修改文件内容）

### 输出摘要

工作区无待提交内容（此前已全部入库），故 commit 未产生新提交；标签 `experiment1-specs-baseline-v1` 创建成功，指向当前 HEAD（`43352ac`）。基线包含：项目简介、澄清问题与裁决、章程、需求规格、用例文本、用例图、领域模型、领域类图、架构说明、包图、数据库设计、风险分析、审查清单、AI 使用日志，以及三张 PlantUML 渲染产物。

### 人工审查结果

人类确认基线内容与命名（`experiment1-specs-baseline-v1`，与 K30 裁决一致）。

### 测试结果

未执行（本阶段无代码产出）

### Git 提交

无新提交（工作区已干净）；tag：`experiment1-specs-baseline-v1` → `43352ac`

---

## 第 21 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

详细设计（设计模型）

### 输入 Prompt 摘要

根据 `specs/02-requirements.md`、`specs/03-use-cases.md`、`specs/05-domain-model.md`、`specs/07-architecture.md`、`specs/13-database-design.md` 生成 `specs/09-design-model.md`：以用例为单元详述至少 8 个用例（办理借书、办理还书、预约图书、查询借阅信息、办理借阅证、添加图书标题、添加馆藏副本、计算超期罚款），每个用例列出 Controller 入口、Application Service、Domain Service、Entity/Aggregate、Repository、DTO、异常、事务边界，并说明类职责与设计模式落点。后续按人工审查意见修订：修正头部「对应模型」引用、UC-011 处理流程补充经办人信息、§2.6 末尾补充时钟抽象。

### Agent 修改文件

- specs/09-design-model.md（生成 + 按审查意见修订，未修改其他文件、未写 src 代码）

### 输出摘要

生成并修订详细设计文档（424 行）。内容覆盖 8 个用例的结构化设计、各类职责说明（表现层/应用服务/领域实体/策略/领域服务/仓储/工厂与值对象）、11 种设计模式落点、关键协作序列与追溯矩阵。修订后头部模型引用指向 `specs/10/11/12-sequence-*.puml`，UC-011 第 5 步写入经办人信息，时钟由 `infrastructure/clock.py` 的 `Clock` 接口提供。

### 人工审查结果

人类提出三处问题：①头部「对应模型」误写为 `10-class-diagram.puml`/`11-sequence-diagrams.puml`；②UC-011 处理流程第 5 步未写入经办人信息；③缺少系统日期/时钟抽象说明。Agent 据上述审查意见逐条修订。

### 测试结果

未执行（设计文档，无代码产出）

### Git 提交

commit `22ac236`：`generate detailed design model`（含本次生成与修订，1 file changed, 424 insertions）

---

## 第 22 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

UML 建模（顺序图）

### 输入 Prompt 摘要

根据 `specs/03-use-cases.md` 与 `specs/09-design-model.md` 生成办理借书用例（UC-011）的 PlantUML 顺序图，写入 `specs/10-sequence-borrow-book.puml`：参与对象至少包含 LibrarianController、CirculationService、BorrowCardRepository、ReaderRepository、LoanRepository、LibraryItemRepository、BorrowPolicyService、Reader、LibraryItem、Loan；表达正常流程及借阅证无效、超额度、超期未还、不可借四类异常，用 `alt/else` 表达分支。后续按人工审查意见修订：修正 `BorrowPolicyService` 命名、补充并发冲突分支、补充权限校验步骤、补充事务边界标注、调整校验调用顺序。

### Agent 修改文件

- specs/10-sequence-borrow-book.puml（生成 + 按审查意见修订，未修改其他文件、未写 src 代码）

### 输出摘要

生成并修订借书顺序图（123 行）。修订后参与对象更正为 `BorrowPolicyRepository` + `BorrowPolicy`；加载规则改为 `PolRepo.get_by_category(...)`；新增 `require_role(LIBRARIAN, SYSTEM_ADMIN)` 权限校验与事务边界 `note`；校验顺序调整为 `is_borrowable → current_loan_count → within_limit → has_overdue`，与异常分支顺序一致；正常流程改调用 `Pol.due_date_from(today)`；并在 `mark_borrowed()` 后新增并发冲突 `alt` 分支（影响行数 == 0 → `ConcurrencyConflictError`）。

### 人工审查结果

人类指出五处问题：①`BorrowPolicyService` 命名错误（应为 Repository + Policy）；②缺并发冲突分支；③缺权限校验步骤；④缺事务边界标注；⑤校验调用顺序与异常分支顺序不一致。Agent 据上述审查意见逐条修订。

### 测试结果

未执行（UML 模型，无代码产出）

### Git 提交

commit `bb65594`：`generate borrow book sequence diagram`（含本次生成与修订，1 file changed, 123 insertions）

---

## 第 23 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

UML 建模（顺序图）

### 输入 Prompt 摘要

根据 `specs/03-use-cases.md` 与 `specs/09-design-model.md` 生成办理还书用例（UC-012）的 PlantUML 顺序图，写入 `specs/11-sequence-return-book.puml`：参与对象至少包含 LibrarianController、CirculationService、LibraryItemRepository、LoanRepository、FineService、FineRuleService、LibraryItem、Loan、FineRecord；表达正常还书流程、图书不是本馆藏书异常、找不到借阅记录异常、超期罚款计算流程；使用 alt/else 表达分支。

### Agent 修改文件

- specs/11-sequence-return-book.puml（生成，未修改其他文件、未写 src 代码）

### 输出摘要

生成还书顺序图（约 90 行）。参与对象覆盖要求的 9 个类/仓储，并额外引入 `BookTitleRepository` 表达「到书分配」分支（UC-012 步骤 7，extend）。以 `alt/else` 表达三处分支：①借阅记录不存在（找不到借阅记录异常）；②借阅记录已归还（重复归还）；③副本不属于本馆（图书不是本馆藏书异常）；并在正常流程内嵌超期罚款计算子分支（days > 0 调用 `FineService.calculate` → `FineRuleService.get_rule` → 生成 `UNPAID` 的 `FineRecord`，否则不生成）。图中以 `note` 标注 BR-015 单事务原子边界。

### 人工审查结果

人类提出五处审查意见（与第 22 次借书顺序图同类问题）：①`FineRuleService` 命名错误（应为 Repository + FineRule 策略）；②缺 `ReservationQueue` 领域服务与到书分配表达；③缺 `title_id` 来源说明；④`LoanRepository.get_by_id` 在 alt 内重复调用；⑤`FineRecord` 缺 `activate/deactivate` 生命周期。上述意见在第 24 次使用中由 Agent 逐条修订。

### 测试结果

未执行（UML 模型，无代码产出）

### Git 提交

已提交：与第 24 次修订合并为同一提交，commit `031bb71` — generate return book sequence diagram

---

## 第 24 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

UML 建模（顺序图修订）

### 输入 Prompt 摘要

根据人工审查意见修订 `specs/11-sequence-return-book.puml`：①将 `FineRuleService` 拆分为 `FineRuleRepository`（`get_by_item_type`）+ `FineRule`（`capped` 封顶）；②补充 `ReservationRepository` 与 `ReservationQueue` 领域服务，到书分配改为经预约队列匹配；③加载 `LibraryItem` 后补充 `title_id` 来源；④合并 `LoanRepository.get_by_id` 为一次调用再分支；⑤补充 `FineRecord` 的 `activate/deactivate` 生命周期。约束：只修改该 puml、不写 src 代码，并据此执行 git add/commit。

### Agent 修改文件

- specs/11-sequence-return-book.puml（按审查意见修订，未写 src 代码）

### 输出摘要

还书顺序图修订完成（重写后 120 行）。`FineRuleService` 拆分为「取规则 → 算金额 → `capped` 封顶」两步；到书分配改为 `ResRepo.find_active_by_title` → `ResQ.allocate`（队首预约置 `READY`、保留期 3 天）；新增 `Item.title_id` 来源步骤；`LoanRepository` 单次查询后按 `Loan | None` 分支；`FineRecord` 创建后补充 `activate/deactivate`。移除已被 `ReservationRepository` 取代的 `BookTitleRepository`。

### 人工审查结果

本条目为对第 23 次生成产物的修订执行；所采纳的 5 项审查意见已记录于第 23 次使用「人工审查结果」中，Agent 逐条落地，未新增其他改动。

### 测试结果

未执行（UML 模型，无代码产出）

### Git 提交

已提交：与第 23 次生成合并为同一提交，commit `031bb71` — generate return book sequence diagram（1 file changed, 120 insertions）

---

## 第 25 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

UML 建模（顺序图）

### 输入 Prompt 摘要

根据 `specs/03-use-cases.md` 与 `specs/09-design-model.md` 生成预约图书用例（UC-014）的 PlantUML 顺序图，写入 `specs/12-sequence-reserve-book.puml`：参与对象至少包含 ReaderController、ReservationService、ReaderRepository、BookTitleRepository、ReservationRepository、Reader、BookTitle、Reservation；表达正常预约流程、读者不存在异常、标题不存在异常、重复预约异常、预约排队顺序。

### Agent 修改文件

- specs/12-sequence-reserve-book.puml（生成，未修改其他文件、未写 src 代码）

### 输出摘要

生成预约顺序图（约 95 行）。参与对象覆盖要求的 8 个类/仓储，并额外引入 `ReservationQueue` 领域服务表达 FIFO 排队与前置校验。以 `alt/else` 表达分支：①读者不存在（`EntityNotFoundError`）；②标题不存在（`EntityNotFoundError`）；③借阅证非 ACTIVE（`CardNotActiveError`，BR-012）；④`ReservationQueue.enqueue` 内三处 `ReservationNotAllowed`——存在可借副本（BR-008）、已达上限 3（BR-011）、重复有效预约（Q6，重复预约异常）。正常流程通过 `queue_position = len(reservations) + 1` 表达 FIFO 排队顺序（按 `created_at` 升序），并标注 BR-015 单事务边界与归还时 `allocate` 按位次匹配的语义。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

未执行（UML 模型，无代码产出）

### Git 提交

尚未提交（待人工审查后入库）

---

## 第 26 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

接口设计（API 规格）

### 输入 Prompt 摘要

根据 `specs/02-requirements.md`、`specs/03-use-cases.md`、`specs/09-design-model.md`、`specs/13-database-design.md` 生成 `specs/14-api-spec.md`：采用 REST API 格式；每个接口含方法/路径、请求参数、响应结果、权限要求、成功场景、失败场景；必须覆盖注册读者、办理借阅证、查询图书、办理借书、办理还书、查询借阅信息、预约图书、添加图书标题、添加馆藏副本、维护规则；并附应用服务方法签名与追溯矩阵。

### Agent 修改文件

- specs/14-api-spec.md（生成，未修改其他文件、未写 src 代码）

### 输出摘要

生成 REST API 规格（约 360 行）。以 FastAPI/REST 形态给出 10 个接口：通用约定（Base URL、X-User-Id/X-Librarian-Id/X-Admin-Id 鉴权头、统一错误响应体、金额以元对外/分存储、枚举取值表、模块路由前缀）；逐接口列方法/路径、权限、请求参数、响应样例、成功场景、失败场景（含 HTTP 码与错误码，覆盖权限不足、不存在、业务规则冲突、并发冲突、规则缺失回滚）；末尾附应用服务方法签名映射表与需求—规则追溯矩阵。借还明确由 LIBRARIAN/SYSTEM_ADMIN 代理经办（§7.1 裁决）、罚款仅 UNPAID（Q7）、规则仅对未来生效（Q11）。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

未执行（接口规格文档，无代码产出）

### Git 提交

已提交：与第 27 次修订合并同一提交，commit `64cfb88` — revise api spec

---

## 第 27 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

接口设计（API 规格修订）

### 输入 Prompt 摘要

根据人工审查意见修订 `specs/14-api-spec.md`：①新增 §2.6 查询/结算超期罚款接口（FR-015/UC-015，GET `/fines`、POST `/fines/calculate`）；②将注册读者唯一键冲突由 409 `BUSINESS_RULE_VIOLATION` 改为 400 `VALIDATION_FAILED`（`code: DUPLICATE_KEY`），与 07-architecture.md §5.3 一致；③§1.2 补充多身份头冲突返回 400 `AMBIGUOUS_IDENTITY`；④§1 开头补充 API 范围声明（删除类接口暂不实现）；⑤还书 404 措辞由「不属于本馆」改为「已剔除」；⑥原 §2.6~§2.10 顺延为 §2.7~§2.11；⑦§3 补充 FineService 两个方法签名、§4 补充 FR-015 追溯行。约束：只修改该文件、不写 src 代码。

### Agent 修改文件

- specs/14-api-spec.md（按审查意见修订，未写 src 代码）

### 输出摘要

API 规格修订完成。新增罚款查询/结算接口（权限 LIBRARIAN/SYSTEM_ADMIN，失败含 403/404/500 RULE_NOT_CONFIGURED）；统一唯一键冲突状态码为 400 DUPLICATE_KEY；补充多 Header 冲突拒绝规则与 API 范围声明；还书措辞与 09-design-model §3.2 对齐；章节顺延重排；附录与追溯矩阵同步补充 UC-015。

### 人工审查结果

本条目为对第 26 次生成产物（14 API 规格）的修订执行；所采纳的审查意见已记录于上方「输入 Prompt 摘要」，Agent 逐条落地。

### 测试结果

未执行（接口规格文档，无代码产出）

### Git 提交

已提交：与第 26 次生成合并同一提交，commit `64cfb88` — revise api spec

---

## 第 28 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

测试设计（测试计划）

### 输入 Prompt 摘要

根据 `specs/02-requirements.md`、`specs/03-use-cases.md`、`specs/09-design-model.md`、`specs/14-api-spec.md` 生成 `specs/15-test-plan.md`：每个用例编号 TC-001…；每个用例含测试目标、前置条件、输入、操作步骤、预期结果；至少覆盖 14 个场景（注册读者成功、办证成功、借书证无效借书失败、借书成功、超额借书失败、超期借书失败、不可借借书失败、还书成功、归还非本馆失败、超期还书生成罚款、查询借阅成功、预约成功、重复预约失败、普通读者越权）；说明哪些为单元测试、哪些为集成测试。约束：只修改 15 文件、不写 src 代码。

### Agent 修改文件

- specs/15-test-plan.md（生成，未修改其他文件、未写 src 代码）

### 输出摘要

生成测试计划（约 230 行）。含测试策略（单元=领域/领域服务+mock Repository；集成=跨层+SQLite，验证事务 BR-015/HTTP 状态码）、环境与 Clock 注入约定；14 个用例 TC-001~TC-014，均含目标/前置/输入/步骤/预期，并标注 HTTP 码与错误码（CARD_NOT_ACTIVE、BORROW_LIMIT_EXCEEDED、OVERDUE_LOAN_EXISTS、ITEM_NOT_AVAILABLE、RESERVATION_NOT_ALLOWED、PERMISSION_DENIED、AMBIGUOUS_IDENTITY 等）；类型汇总认定单元测试 8 项（TC-001/002/003/005/006/007/010/013）、集成测试 6 项（TC-004/008/009/011/012/014）；附追溯矩阵与删除类接口后续补充说明。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

未执行（测试计划文档，无代码产出）

### Git 提交

已提交：与第 29 次修订合并同一提交，commit `78ddf41` — revise test plan。

---

## 第 29 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

测试设计（测试计划修订）

### 输入 Prompt 摘要

根据人工审查意见修订 `specs/15-test-plan.md`：①新增 TC-015（罚款独立查询与结算，FR-015/UC-015，集成测试，覆盖 GET /fines 与 POST /fines/calculate，含 403 与 500 RULE_NOT_CONFIGURED 回滚）；②新增 TC-016（并发借阅同一副本仅一个成功，FR-011/BR-015/NFR-004，集成并发，409 CONCURRENCY_CONFLICT）；③新增 TC-017（到书分配 FIFO，UC-012/BR-009/BR-010，队首 READY、副本 RESERVED、expire_at=ready_at+3天）；④新增 TC-018（保留期超时释放，BR-010，READY 超时→CANCELLED 释放给下一位）；⑤修正 TC-009 措辞（记录不存在或已 RETURNED→404「借阅记录不存在或已归还」）；⑥更新 §3 汇总表（单元 8 / 集成 10）、§4 追溯矩阵、§5（删除已升格的并发与预约分配条目）。约束：只修改 15 文件、不写 src 代码。

### Agent 修改文件

- specs/15-test-plan.md（按审查意见修订，未写 src 代码）

### 输出摘要

测试计划修订完成（v2）。新增 TC-015~TC-018 四个集成测试用例，分别覆盖罚款查询/结算与权限/规则缺失、并发借书互斥、预约 FIFO 到书分配、保留期超时释放；TC-009 前置与预期改为「记录不存在或已 RETURNED→404 借阅记录不存在或已归还」；§3 汇总认定单元测试 8 项、集成测试 10 项；§4 追溯矩阵补充 TC-015~018 行；§5 删除已升格的并发与预约分配说明，保留删除类接口补充项。

### 人工审查结果

本条目为对第 28 次生成产物（15 测试计划）的修订执行；所采纳的审查意见已记录于上方「输入 Prompt 摘要」，Agent 逐条落地。

### 测试结果

未执行（测试计划文档，无代码产出）

### Git 提交

已提交：与第 28 次合并同一提交，commit `78ddf41` — revise test plan。

---

## 第 30 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

实现规划（任务分解）

### 输入 Prompt 摘要

根据所有 specs 生成 `specs/16-tasks.md`：任务粒度适合编码 Agent 一次完成；每个任务含任务编号/任务目标/输入规格/允许修改文件/不允许修改文件/实现要求/验收标准/建议测试；顺序为初始化项目结构→领域实体→Repository→借阅规则策略→罚款规则策略→读者与借阅证管理→图书标题与馆藏管理→借书→还书→预约→查询→管理员权限→完善测试；明确要求实现阶段不得修改 baseline specs；只修改 16 文件。

### Agent 修改文件

- specs/16-tasks.md（新建实现任务分解，T-01~T-13，未写 src 代码）

### 输出摘要

生成实现任务分解文档（v1），共 13 个任务（T-01~T-13）覆盖项目骨架、领域实体、Repository、借阅/罚款策略、读者与借阅证、标题与馆藏、借书、还书、预约、查询、管理员权限、测试完善。每个任务含 8 项要求，并标注前置依赖、关联用例与业务规则。明确「基线规格（specs/** 与 constitution.md）实现阶段禁止修改」，并引用 15-test-plan 的 TC-001~TC-018 作为建议测试，删除类接口（FR-003/005/007/009）标注本迭代不实现、测试待后续补充。

### 人工审查结果

第 30 次产物（16 任务分解）已按人工审查意见修订，详见下方「第 31 次使用」。修订要点：拆分原 T-02 为 T-02a/b/c 并顺延依赖；修正 T-09/T-10 依赖关系（方案 B，还书仅调用预约分配的 allocate/release_expired）；补充 T-11 范围说明（手动结算归入 T-12）、T-13 并发测试细节。

### 测试结果

未执行（任务分解文档，无代码产出）

### Git 提交

已与第 31 次修订合并提交（见下方第 31 次条目）。

---

## 第 31 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

实现规划（任务分解修订）

### 输入 Prompt 摘要

根据人工审查意见修订 `specs/16-tasks.md`：①拆分原 T-02 为 T-02a（领域值对象与枚举）、T-02b（领域实体与状态机）、T-02c（工厂与 Repository 抽象接口），各含 8 项要素并明确依赖链 T-01→T-02a→T-02b→T-02c→后续；后续任务编号保持（T-03~T-13）；②修正 T-09/T-10 依赖（方案 B）：T-09 前置依赖含 T-10 且注明其 allocate/release_expired 须先完成，T-09 允许修改文件删除 reservation_queue.py 改为「不修改、仅调用」，T-10 保留该文件；③补充 T-13 并发测试细节（独立临时文件库、check_same_thread=False、poolclass=StaticPool、threading/asyncio 双 POST /loans）；④补充 T-11 范围说明（list_loans/list_unpaid 查询，POST /fines/calculate 手动结算归入 T-12）；⑤更新任务总览表。约束：只修改 16 文件、不写 src 代码。

### Agent 修改文件

- specs/16-tasks.md（按审查意见修订，未写 src 代码）

### 输出摘要

任务分解修订完成（v2）。原 T-02 拆分为 T-02a/b/c 三个任务，分别落地值对象与枚举、领域实体与状态机、工厂与 Repository 抽象接口，依赖链串接；T-09 与 T-10 采用方案 B 解耦（还书仅调用预约分配的 allocate/release_expired，不再修改该文件）；T-11 明确查询范围并将手动结算移出至 T-12，T-12 同步承接 FineService.calculate 手动结算实现；T-13 补充并发测试具体工程细节（独立于 :memory: 的临时文件库、StaticPool、多线程/协程验证 201 vs 409）；任务总览表相应更新为 15 个任务（T-01、T-02a/b/c、T-03~T-13）。

### 人工审查结果

本条目为对第 30 次生成产物（16 任务分解）的修订执行；所采纳的审查意见已记录于上方「输入 Prompt 摘要」，Agent 逐条落地。

### 测试结果

未执行（任务分解文档，无代码产出）

### Git 提交

已提交：与第 30 次合并同一提交。

---

## 第 32 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

编码实现（T-01 初始化项目结构）

### 输入 Prompt 摘要

执行 T-01：初始化分层项目骨架。依据 `specs/16-tasks.md` 与 `specs/07-architecture.md` §3.1，创建 `pyproject.toml` / `requirements.txt`；`src` 下 api / application / domain / infrastructure 四层目录骨架（含 `__init__.py`）；`src/main.py`（FastAPI 应用 + `GET /health`，不自动建库）；`infrastructure/db.py`（`Base` + 引擎/会话工厂 + WAL + 外键 + `init_db`）；`infrastructure/clock.py`（`Clock` / `SystemClock` / `FixedClock`）；`infrastructure/seed.py`（占位，仅建表）；`tests/conftest.py`（隔离内存库 + `FixedClock` 注入）；`README.md` 占位。按用户三项修正：`main.py` 移除自动 `init_db`、`src/api/dependencies.py` 与 `src/api/error_handlers.py` 占位、明确 `seed.py` 仅建表。约束：不修改 `specs/**`；domain 层不 import fastapi/sqlalchemy；不实现业务逻辑。

### Agent 修改文件

- `pyproject.toml`（新建）
- `requirements.txt`（新建）
- `README.md`（新建）
- `src/__init__.py`（新建，包占位）
- `src/api/__init__.py`、`src/api/routers/__init__.py`、`src/api/schemas/__init__.py`（新建，包占位）
- `src/api/dependencies.py`（新建，T-06 占位）
- `src/api/error_handlers.py`（新建，T-06 占位）
- `src/application/__init__.py`（新建，包占位）
- `src/domain/__init__.py`、`src/domain/model/__init__.py`、`src/domain/common/__init__.py`、`src/domain/policy/__init__.py`、`src/domain/service/__init__.py`、`src/domain/repository/__init__.py`（新建，包占位）
- `src/infrastructure/__init__.py`、`src/infrastructure/orm_models/__init__.py`、`src/infrastructure/repositories/__init__.py`、`src/infrastructure/mappers/__init__.py`（新建，包占位）
- `src/infrastructure/db.py`（新建）
- `src/infrastructure/clock.py`（新建）
- `src/infrastructure/seed.py`（新建，占位）
- `src/main.py`（新建）
- `tests/__init__.py`、`tests/unit/__init__.py`、`tests/integration/__init__.py`、`tests/api/__init__.py`（新建，包占位）
- `tests/conftest.py`（新建）
- `tests/api/test_health.py`（新建，/health 冒烟测试）

### 输出摘要

T-01 骨架完成：分层包结构就绪（无业务逻辑）；`db.py` 提供 `Base` + WAL + 外键 + `init_db`；`clock.py` 提供三种时钟；`seed.py` 仅建表占位；`main.py` 仅装配应用与 `/health` 且不自动建库；`conftest.py` 提供隔离内存库与 `FixedClock`。验证：`pytest -v` 1 passed（health 冒烟测试），`python -c "from src.main import app"` 输出 ok。`domain` 层各包不含任何 import（fastapi/sqlalchemy 均未引入）。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

`pytest -v`：1 passed（`tests/api/test_health.py::test_health_returns_200`）；`python -c "from src.main import app"` 输出 ok。无业务逻辑测试（业务逻辑在 T-02 起实现）。

### Git 提交

待提交（用户确认中，尚未 commit）。

---

## 第 33 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

编码实现（T-02a 领域值对象与枚举）

### 输入 Prompt 摘要

实现 T-02a：在 src/domain/common/ 下落地领域值对象、9 个枚举与异常层级。值对象：Money（以「分」int 存储、from_yuan/as_yuan/capped、+ - * 与比较运算，禁止 float）、Barcode（非空校验）、ISBN（可空）、ReaderNumber（学号/工号、非空）、BorrowPeriod（days>0、days()/as_timedelta()、__eq__/__hash__）。9 枚举（ReaderCategory/CardStatus/ItemStatus/ItemType/Language/LoanStatus/ReservationStatus/FineStatus/Role）以 str,Enum 定义、value 严格对齐 specs/14-api-spec.md §1.4。异常层级：DomainError → BusinessRuleViolation（CardNotActiveError/BorrowLimitExceeded/OverdueLoanExists/ItemNotAvailable/ReservationNotAllowed/InflightBusinessExists）→ EntityNotFoundError/ValidationError/ConcurrencyConflictError/ConfigurationError；仅抛出不捕获，details 由 T-06 error_handlers 读取；附 ValidationError 与 pydantic.ValidationError 区分注释。约束：仅改 src/domain/common/* 与 tests/unit/domain/common/*；domain 层禁止 import fastapi/sqlalchemy；不实现业务逻辑。

### Agent 修改文件

- `src/domain/common/enums.py`（新建，9 枚举）
- `src/domain/common/money.py`（新建，Money 值对象）
- `src/domain/common/barcode.py`（新建，Barcode 值对象）
- `src/domain/common/isbn.py`（新建，ISBN 值对象）
- `src/domain/common/reader_number.py`（新建，ReaderNumber 值对象）
- `src/domain/common/borrow_period.py`（新建，BorrowPeriod 值对象）
- `src/domain/common/errors.py`（新建，异常层级）
- `src/domain/common/__init__.py`（修改，集中再导出）
- `tests/unit/domain/__init__.py`（新建，包占位）
- `tests/unit/domain/common/__init__.py`（新建，包占位）
- `tests/unit/domain/common/test_money.py`（新建，Money 单测）
- `tests/unit/domain/common/test_enums.py`（新建，枚举取值单测）
- `tests/unit/domain/common/test_errors.py`（新建，异常层级单测）

### 输出摘要

T-02a 完成：领域值对象与枚举就绪，Money 以分存储杜绝浮点比较，9 枚举与 §1.4 严格一致，异常层级完整且 BusinessRuleViolation 携带 details。验证：pytest -v 20 passed（新增 19 个 common 单测 + 既有 /health 冒烟测试）；findstr 确认 src/domain 内无 import fastapi / import sqlalchemy；值对象仅依赖标准库与同包 errors。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

`pytest -v`：20 passed（`tests/unit/domain/common/test_money.py` 6、`test_enums.py` 9、`test_errors.py` 4；`tests/api/test_health.py` 1）。禁止依赖检查：src/domain 无 fastapi/sqlalchemy 引用。

### Git 提交

待提交（用户确认中，尚未 commit）。

---

## 第 34 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

编码实现（T-02b 领域实体与状态机）

### 输入 Prompt 摘要

实现 T-02b：在 src/domain/model/ 下落地领域实体与状态机（STI 继承 + 状态封装）。实体：Reader（ABC）/StudentReader/TeacherReader（allowed_categories 抽象、category 校验）、BorrowCard（issue/report_lost/freeze/cancel 状态机，cancel 仅置 CANCELLED 不动 deleted）、BookTitle（聚合根：add/remove_item、available_items、has_available_item、next_reservation FIFO）、LibraryItem（ABC）/Book/Magazine/Thesis（item_type 由 language 决定，mark_borrowed/available/reserved/unavailable 状态机，UNAVAILABLE 终态且 mark_unavailable 不动 deleted）、Loan（聚合根：create 工厂按 policy.loan_days 算 due_date、is_overdue、overdue_days 自然日、return_item 重复归还被拒）、Reservation（mark_ready 保留期 3 天、is_expired、cancel、fulfill）、FineRecord（默认 UNPAID、金额用 Money）、Librarian/SystemAdmin（has_role/is_active）。用户三处修正：id 为 int|None 且 Loan.create 返回 id=None 由 T-03 Repository 分配；BorrowCard.cancel 与 LibraryItem.mark_unavailable 仅置状态不动 deleted（13-database-design uq_cards_active_reader 索引条件）；can_reserve(reservations, max_reservations) 上限参数化、仅校验本人有效预约数。建议：Reader 的证属性命名 borrow_card。约束：仅改 src/domain/model/* 与 tests/unit/domain/model/*；严禁 import fastapi/sqlalchemy、严禁 import src.domain.policy.*；Loan.create 以鸭子类型读取 policy.loan_days（T-04 BorrowPolicy 须暴露 loan_days:int 兼容）。

### Agent 修改文件

- `src/domain/model/reader.py`（新建，Reader/StudentReader/TeacherReader）
- `src/domain/model/borrow_card.py`（新建，BorrowCard 状态机）
- `src/domain/model/book_title.py`（新建，BookTitle 聚合根）
- `src/domain/model/library_item.py`（新建，LibraryItem/Book/Magazine/Thesis 状态机）
- `src/domain/model/loan.py`（新建，Loan 聚合根 + create 工厂）
- `src/domain/model/reservation.py`（新建，Reservation 状态机）
- `src/domain/model/fine_record.py`（新建，FineRecord 聚合根）
- `src/domain/model/staff.py`（新建，Librarian/SystemAdmin）
- `src/domain/model/__init__.py`（修改，集中再导出）
- `tests/unit/domain/model/__init__.py`（新建，包占位）
- `tests/unit/domain/model/test_reader.py`（新建）
- `tests/unit/domain/model/test_borrow_card.py`（新建）
- `tests/unit/domain/model/test_library_item.py`（新建）
- `tests/unit/domain/model/test_loan.py`（新建）
- `tests/unit/domain/model/test_reservation.py`（新建）
- `tests/unit/domain/model/test_fine_record.py`（新建）
- `tests/unit/domain/model/test_admin.py`（新建）
- `tests/unit/domain/model/test_book_title.py`（新建）

### 输出摘要

T-02b 完成：领域实体与状态机就绪，状态转换全部封装于实体内（外部不可直接置 status），金额严格用 Money，逻辑删除用 deleted 标记且与状态解耦（cancel/mark_unavailable 不动 deleted）。验证：pytest -v 50 passed（新增 30 个 model 单测 + 既有 20 个 common/health 测试）；findstr 确认 src/domain 内无 import fastapi / import sqlalchemy；实体仅依赖 src.domain.common 与标准库，未触碰 policy/。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

`pytest -v`：50 passed（tests/unit/domain/model/* 8 个文件 30 个用例 + tests/unit/domain/common/* 19 个 + tests/api/test_health.py 1 个）。禁止依赖检查：src/domain 无 fastapi/sqlalchemy 引用。

### Git 提交

待提交（用户确认中，尚未 commit）。

## 第 35 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

编码实现（T-02c 工厂与 Repository 抽象接口）

### 输入 Prompt 摘要

实现 T-02c：在 src/domain/factory.py 落地 ReaderFactory / LibraryItemFactory 两个无状态工厂；在 src/domain/repository/ 下定义 9 个 Repository 抽象接口（Reader/BorrowCard/BookTitle/LibraryItem/Loan/Reservation/FineRecord/BorrowPolicy/FineRule）。工厂按 ReaderCategory→StudentReader/TeacherReader、ItemType→Book/Magazine/Thesis 路由并推导 language；registered_at 改为工厂必填（keyword-only，不调 date.today()，由调用方经 Clock 注入，D7-A）；contact 因 Reader.__init__ 为必填 str，None 时默认 ""；必填值对象 reader_number/barcode 为 None 抛 ValidationError（D6-A）；id 默认 None（不生成 uuid，补充 1）；工厂不传 deleted（补充 2）。9 个 Repository 仅声明 @abstractmethod，无方法体；BorrowPolicy/FineRule 实体由 T-04/T-05 实现，接口用 TYPE_CHECKING 前向引用；try_mark_borrowed 声明为状态条件更新（BR-015）。约束：仅改 src/domain/factory.py 与 src/domain/repository/*；禁止 import fastapi/sqlalchemy/ORM；不 import src.domain.policy.*。

### Agent 修改文件

- `src/domain/factory.py`（新建，两个无状态工厂）
- `src/domain/repository/__init__.py`（修改，集中再导出 9 个接口）
- `src/domain/repository/reader_repository.py`（新建）
- `src/domain/repository/borrow_card_repository.py`（新建）
- `src/domain/repository/book_title_repository.py`（新建）
- `src/domain/repository/library_item_repository.py`（新建）
- `src/domain/repository/loan_repository.py`（新建）
- `src/domain/repository/reservation_repository.py`（新建）
- `src/domain/repository/fine_record_repository.py`（新建）
- `src/domain/repository/borrow_policy_repository.py`（新建，前向引用）
- `src/domain/repository/fine_rule_repository.py`（新建，前向引用）
- `tests/unit/domain/factory/__init__.py`（新建，包占位）
- `tests/unit/domain/factory/test_reader_factory.py`（新建，ReaderFactory 单测）
- `tests/unit/domain/factory/test_library_item_factory.py`（新建，LibraryItemFactory 单测）
- `tests/unit/domain/repository/__init__.py`（新建，包占位）
- `tests/unit/domain/repository/test_repository_interfaces.py`（新建，ABC 与抽象方法元数据校验）

### 输出摘要

T-02c 完成：工厂封装分类→子类构造逻辑（避免分支散落、保证与枚举一致），9 个 Repository 抽象接口就绪、返回领域实体且不依赖 ORM。验证：pytest -v 63 passed（新增 13 个 factory/repository 单测 + 既有 50 个）；findstr 确认 src/domain 内无 import fastapi / import sqlalchemy；BorrowPolicy/FineRule 接口仅以 TYPE_CHECKING 前向引用，未触碰 policy 包。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

`pytest -v`：63 passed（tests/unit/domain/factory/* 11 个用例、tests/unit/domain/repository/* 2 个用例、tests/unit/domain/model/* 30 个、tests/unit/domain/common/* 19 个、tests/api/test_health.py 1 个）。禁止依赖检查：src/domain 无 fastapi/sqlalchemy 引用。

### Git 提交

待提交（用户确认中，尚未 commit）。

---

## 第 36 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

编码实现（T-03a ORM 模型 + Mapper + 建表 DDL + 3 条部分唯一索引）

### 输入 Prompt 摘要

实现 T-03a：在 src/infrastructure/orm_models/* 落地 11 张表 ORM（readers / borrow_cards / librarians / system_admins / book_titles / library_items / loans / reservations / borrow_policies / fine_rules / fine_records），单表继承映射读者与馆藏副本；3 条部分唯一索引（uq_cards_active_reader / uq_loans_active_item / uq_reservations_active）用 Index(..., sqlite_where=text(...)) 放入 __table_args__；在 src/infrastructure/mappers/* 实现 8 个 ORM↔领域实体双向 Mapper（reader / library_item 经 Factory 按判别列重建子类，其余直接映射），金额 int 分↔Money、ISO 字符串↔date/datetime、TEXT↔Enum、int↔bool。约束：仅改 infrastructure/orm_models/*、infrastructure/mappers/*、tests/integration/infrastructure/*；禁止改 src/domain/**；允许 import sqlalchemy；不实现 Repository 方法体（T-03b）与应用服务/路由/种子；不实现 BorrowPolicy/FineRule 实体。

### Agent 修改文件

- `src/infrastructure/orm_models/__init__.py`（新建，集中导出 11 表 ORM）
- `src/infrastructure/orm_models/reader.py`（新建，单表继承 + reader_category CHECK）
- `src/infrastructure/orm_models/borrow_card.py`（新建，含 uq_cards_active_reader 部分唯一索引）
- `src/infrastructure/orm_models/librarian.py`（新建）
- `src/infrastructure/orm_models/system_admin.py`（新建）
- `src/infrastructure/orm_models/book_title.py`（新建，item_type 可空 + CHECK）
- `src/infrastructure/orm_models/library_item.py`（新建，单表继承 + 3 条 CHECK）
- `src/infrastructure/orm_models/loan.py`（新建，含 uq_loans_active_item 部分唯一索引）
- `src/infrastructure/orm_models/reservation.py`（新建，含 uq_reservations_active 部分唯一索引）
- `src/infrastructure/orm_models/borrow_policy.py`（新建，建表，mapper 延后）
- `src/infrastructure/orm_models/fine_rule.py`（新建，建表，mapper 延后）
- `src/infrastructure/orm_models/fine_record.py`（新建）
- `src/infrastructure/mappers/__init__.py`（新建，集中再导出 8 个 Mapper）
- `src/infrastructure/mappers/reader_mapper.py`（新建）
- `src/infrastructure/mappers/library_item_mapper.py`（新建）
- `src/infrastructure/mappers/borrow_card_mapper.py`（新建）
- `src/infrastructure/mappers/book_title_mapper.py`（新建，不 eager 集合）
- `src/infrastructure/mappers/loan_mapper.py`（新建）
- `src/infrastructure/mappers/reservation_mapper.py`（新建）
- `src/infrastructure/mappers/fine_record_mapper.py`（新建）
- `src/infrastructure/mappers/staff_mapper.py`（新建）
- `tests/integration/infrastructure/conftest.py`（新建，本地 conftest 导入 orm_models 注册表）
- `tests/integration/infrastructure/test_orm_schema.py`（新建，11 表/约束/3 索引）
- `tests/integration/infrastructure/test_partial_unique_indexes.py`（新建，6 个并发安全用例）
- `tests/integration/infrastructure/test_mappers.py`（新建，10 个双向转换用例）

### 输出摘要

T-03a 完成：11 张表 ORM 全部对齐 specs/13-database-design.md §2 字段与 CHECK；3 条部分唯一索引经 sqlite_master sql 验证谓词正确；8 个 Mapper 经 Factory / 直接映射实现 ORM↔领域双向转换，STI 判别列重建子类且无关子类列置 NULL（§7.3），BookTitle 不 eager 加载集合（D-修正3）。`db.py` 未改动。

针对用户四处调整：(1) D-defaults-A：时间戳列（registered_at/issued_at/updated_at/created_at 等）不设 Python 默认值，仅 version 保留 default=0，生成时机归 T-03b Repository 注入 Clock；(2) D-sti 修正2：Reader/LibraryItem 经 Factory 重建时透传 id=orm.id；(3) D-修正3：book_title_mapper 仅映射标题自身字段，items=[]/reservations=[]；(4) D-修正4 选方案 B：根 tests/conftest.py 不在本任务允许改动范围，故用子树本地 conftest 覆盖并导入 orm_models，T-03b repository 测试将复用同子树 conftest。policy_mapper（BorrowPolicy/FineRule）因领域实体归 T-04/T-05 且 domain 冻结，按 D-policy 延后，仅建两张 ORM 表。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

`pytest -v`：84 passed（既有 63 个；本任务新增 21 个：test_orm_schema 5 个、test_partial_unique_indexes 6 个、test_mappers 10 个）。禁止依赖检查：src/domain 无 sqlalchemy/fastapi 引用。

### Git 提交

待提交（用户确认中，尚未 commit）。

---

## 第 37 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

编码实现（T-03b Repository 实现：9 个 SQLAlchemy Repository 方法体）

### 输入 Prompt 摘要

实现 T-03b：在 src/infrastructure/repositories/* 落地 9 个 Repository 的具体方法（SQLAlchemy 实现），承接 T-03a 的 ORM 与 Mapper。约束：仅新建 src/infrastructure/repositories/* 与 tests/integration/repositories/*；严禁修改 src/domain/**、orm_models/**、mappers/**、specs/**；不实现应用服务/路由/种子；允许 import sqlalchemy / orm_models / mappers / domain.model / domain.common / domain.repository / infrastructure.clock.Clock。

关键实现约束（A 时间戳注入）：BookTitle / Loan 领域实体无 created_at 字段，Repository 在 to_orm 后直接对 ORM 设 created_at（方案 A，注入发生在 ORM 层，不在领域层）；fine_records.created_at 可空时由 Repository 注入 clock.today()；book_titles / loans / reservations 的 created_at 为 String(19) 用 clock.now().isoformat()，fine_records 为 String(10) 用 clock.today().isoformat()。

（B 逻辑删除过滤）：readers / borrow_cards / book_titles / library_items 查询默认 deleted=0；loans / reservations 无 deleted（reservation 用 status 表达）。

（C 事务边界）：Repository 不 commit / rollback，Session 由应用服务层注入。

（D 并发控制）：LibraryItemRepository.try_mark_borrowed 用状态条件更新（WHERE status='AVAILABLE' AND deleted=0 AND (version=expected OR expected IS NULL)，SET status='BORROWED', version=version+1），返回 rowcount>0，执行后 expire_all（UPDATE 绕过 Unit of Work，全量失效最安全）。

（E 9 个 Repository 实现清单）：reader / borrow_card / book_title / library_item / loan / reservation / fine_record 全部 save/get/find 方法；borrow_policy / fine_rule 仅占位（方法抛 NotImplementedError，T-04 / T-05 与实体一并落地）。通用 persist 在更新路径跳过 id / version / created_at，避免乐观锁被置 NULL。

（G 集成测试）：自建 tests/integration/repositories/conftest（复用 infrastructure/conftest 的表注册模式）；7 个测试文件 + test_clock_injection 覆盖往返、逻辑删除、3 个部分唯一索引 IntegrityError、FIFO、Clock 注入。

### Agent 修改文件

- `src/infrastructure/repositories/__init__.py`（新建，集中再导出 9 个实现类）
- `src/infrastructure/repositories/_base.py`（新建，persist 通用新增/更新，跳过 id/version/created_at）
- `src/infrastructure/repositories/reader_repository.py`（新建）
- `src/infrastructure/repositories/borrow_card_repository.py`（新建）
- `src/infrastructure/repositories/book_title_repository.py`（新建，created_at 注入）
- `src/infrastructure/repositories/library_item_repository.py`（新建，try_mark_borrowed + expire_all）
- `src/infrastructure/repositories/loan_repository.py`（新建，created_at 注入）
- `src/infrastructure/repositories/reservation_repository.py`（新建，FIFO 排序）
- `src/infrastructure/repositories/fine_record_repository.py`（新建，created_at 注入）
- `src/infrastructure/repositories/borrow_policy_repository.py`（新建，占位 NotImplementedError）
- `src/infrastructure/repositories/fine_rule_repository.py`（新建，占位 NotImplementedError）
- `tests/integration/repositories/conftest.py`（新建，导入 orm_models 注册 11 表）
- `tests/integration/repositories/test_reader_repository.py`（新建）
- `tests/integration/repositories/test_borrow_card_repository.py`（新建）
- `tests/integration/repositories/test_library_item_repository.py`（新建）
- `tests/integration/repositories/test_loan_repository.py`（新建）
- `tests/integration/repositories/test_reservation_repository.py`（新建）
- `tests/integration/repositories/test_fine_record_repository.py`（新建）
- `tests/integration/repositories/test_borrow_policy_repository.py`（新建）
- `tests/integration/repositories/test_fine_rule_repository.py`（新建）
- `tests/integration/repositories/test_clock_injection.py`（新建）

### 输出摘要

T-03b 完成：9 个 Repository 方法体全部落地，承接 T-03a 的「ORM 不生成时间戳」债务——created_at 由 Repository 经 Clock 注入（BookTitle / Loan 领域实体无该字段，注入发生在 ORM 层）；reader / borrow_card / book_title / library_item / loan / reservation / fine_record 的查询遵循逻辑删除过滤（B 约束）；try_mark_borrowed 实现状态条件更新与乐观锁（D 约束），更新后 expire_all 避免 Unit-of-Work 脏读；Repository 不管理事务（C 约束）；borrow_policy / fine_rule 仅占位（T-04 / T-05 与实体一并落地，模块可 import）。通用 persist 在更新路径跳过 id / version / created_at，避免乐观锁被置 NULL。

### 人工审查结果

第 37 次使用（T-03b Repository 实现）经用户验证通过：pytest 全量 108 passed（84 既有 + 24 新增），4 项 grep/status 自检通过（src/domain 无 fastapi、repositories 无 commit/rollback、repositories 无 date.today/datetime.now、git status 仅允许文件变动）。

### 测试结果

pytest 108 passed（84 既有 + 24 新增：reader 3 / borrow_card 3 / library_item 4 / loan 3 / reservation 4 / fine_record 2 / policy 1 / rule 1 / clock_injection 3）；4 项 grep/status 自检通过。

### Git 提交

已于 commit 8660654 提交（complete T-03b repository implementations，22 files changed, 1230 insertions(+), 6 deletions(-)）。

---

## 第 38 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

编码实现（T-04 借阅规则策略 BorrowPolicy）

### 输入 Prompt 摘要

实现 T-04：BorrowPolicy 策略实体（category / max_books / loan_days / updated_at，无 id / deleted / version；loan_days 以 @property 暴露为 int 满足 Loan.create 鸭子类型约定；within_limit / due_date_from 按自然日；参数校验拒绝非枚举 category、非正 max_books / loan_days，并防护 bool 伪装 int）；新建 policy_mapper 双向转换（to_orm 故意不写 updated_at，归 Repository 经 Clock 注入）；替换 BorrowPolicyRepository 占位实现（get_by_category / find_all / save 注入 updated_at 并支持同 category 更新路径）；seed.py 幂等写入 BR-002 5 条默认规则（经 Repository + SystemClock）；repos/__init__ 再导出抽象 BorrowPolicyRepository 满足 H.4 import；新增单测（5 分类参数化、within_limit、due_date_from、校验、鸭子类型、__repr__）与集成测试（往返、find_all=5、更新而非新增、clock 注入、mapper 双向）。

### Agent 修改文件

- `src/domain/policy/__init__.py`（新建，再导出 BorrowPolicy）
- `src/domain/policy/borrow_policy.py`（新建，BorrowPolicy 策略实体）
- `src/infrastructure/mappers/policy_mapper.py`（新建，BorrowPolicy ORM ↔ 领域 Mapper）
- `src/infrastructure/mappers/__init__.py`（追加 policy_mapper 导出并更新注释）
- `src/infrastructure/repositories/borrow_policy_repository.py`（替换占位为真实实现）
- `src/infrastructure/repositories/__init__.py`（再导出抽象 BorrowPolicyRepository）
- `src/infrastructure/seed.py`（追加 BR-002 5 条默认规则种子）
- `tests/unit/domain/policy/__init__.py`（新建）
- `tests/unit/domain/policy/test_borrow_policy.py`（新建）
- `tests/integration/repositories/test_borrow_policy_repository.py`（替换占位测试）

### 输出摘要

T-04 完成：BorrowPolicy 作为策略对象落地，无 id / deleted / version，loan_days 以 @property 暴露 int（T-02b Loan.create 鸭子类型约定，保证 T-08 不崩）；due_date_from 按自然日加 loan_days；参数校验拒绝非枚举 category、非正 max_books / loan_days、bool 伪装。policy_mapper.to_orm 不写 updated_at（"时间戳注入发生在 ORM 层，不在领域层"），由 Repository.save 写 clock.now().isoformat 并覆盖（新建 / 更新均刷新 updated_at）。Repository.save 支持同 category 更新（按 category 查现存行取其主键赋给 transient orm，使 _base.persist 走更新路径），唯一约束 uq_policies_category 保证不重复插入。seed_database 幂等（已有记录则跳过），经 Repository + SystemClock 写 5 条 BR-002 规则（JUNIOR_COLLEGE 3/30、UNDERGRADUATE 5/30、POSTGRADUATE 10/60、DOCTORAL 15/60、TEACHER 20/90）。repos/__init__ 再导出抽象 BorrowPolicyRepository 以通过 H.4 import 校验。

### 人工审查结果

第 38 次使用（T-04 借阅规则策略）经用户验证通过：pytest 126 passed（含新增种子幂等测试 test_seed_is_idempotent），4 项 grep/import/status 自检通过（H.2 src/domain 无 fastapi、H.3 policy 与 repository 无 date.today/datetime.now、H.4 抽象 BorrowPolicyRepository 可导入、H.5 git status 仅允许文件变动 + 19-ai-usage-log.md）。

### 测试结果

pytest 126 passed（108 既有 + 18 新增：unit/domain/policy 13、integration/repositories/test_borrow_policy_repository 6（含 test_seed_is_idempotent）；原占位测试 1 被替换）；4 项 grep/import/status 自检通过（H.2 src/domain 无 fastapi、H.3 policy 与 repository 无 date.today/datetime.now、H.4 抽象 BorrowPolicyRepository 可导入、H.5 git status 仅允许文件变动 + 19-ai-usage-log.md）。

### Git 提交

已于 commit b3cdd0c 提交（complete T-04 borrow policy strategy，11 files changed, 421 insertions(+), 57 deletions(-)）。

---

## 第 39 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

编码实现（T-05 罚款规则策略 FineRule + FineCalculator）

### 输入 Prompt 摘要

实现 T-05：FineRule 策略实体（item_type / daily_rate(Money) / cap(Money) / updated_at，无 id / deleted / version；capped / rate；校验 ItemType 成员、daily_rate / cap 为 Money、daily_rate.cents >= 0、cap.cents > 0）；FineCalculator 纯函数领域服务（overdue_days / calculate 未超期返回 None 并经 rule.capped 封顶 / calculate_for_reader 使用 (Loan, ItemType) 分组签名，规则缺失抛 ConfigurationError，无 Session / Repository / Clock）；fine_rule_mapper 双向（Money ↔ cents，to_orm 不写 updated_at 归 Repository 注入）；替换 FineRuleRepository 占位（get_by_item_type / find_all / save 注入 updated_at 并支持同 item_type 更新）；seed.py 幂等追加 BR-003 / BR-004 5 条罚款规则；repos/__init__ 再导出抽象 FineRuleRepository；单测（FineRule 校验 / 封顶、FineCalculator 场景 A/B/C/None/缺规则/纯函数）+ 集成测试（往返 / find_all=5 / 更新非新增 / clock 注入 / mapper 双向 / 种子幂等）。

### Agent 修改文件

- `src/domain/policy/fine_rule.py`（新建，FineRule 策略实体）
- `src/domain/policy/__init__.py`（追加 FineRule 导出）
- `src/domain/service/fine_calculator.py`（新建，FineCalculator 领域服务）
- `src/domain/service/__init__.py`（导出 FineCalculator）
- `src/infrastructure/mappers/fine_rule_mapper.py`（新建，FineRule ORM ↔ 领域 Mapper）
- `src/infrastructure/mappers/__init__.py`（追加 fine_rule_mapper 导出）
- `src/infrastructure/repositories/fine_rule_repository.py`（替换占位为真实实现）
- `src/infrastructure/repositories/__init__.py`（再导出抽象 FineRuleRepository）
- `src/infrastructure/seed.py`（追加 BR-003 / BR-004 5 条默认罚款规则）
- `tests/unit/domain/policy/test_fine_rule.py`（新建）
- `tests/unit/domain/service/test_fine_calculator.py`（新建）
- `tests/integration/repositories/test_fine_rule_repository.py`（替换占位测试）

### 输出摘要

T-05 完成：FineRule 作为策略对象落地（金额全以 Money 分计、无 float）；FineCalculator 为纯函数领域服务，calculate 未超期返回 None（非 Money(0)）、经 rule.capped 复用 Money.capped 封顶、calculate_for_reader 因 Loan 无 item_type 采用 (Loan, ItemType) 分组签名且规则缺失抛 ConfigurationError，全程不引用 Session / Repository / Clock / 数据库。fine_rule_mapper.to_orm 不写 updated_at（"时间戳注入发生在 ORM 层，不在领域层"），由 Repository.save 写 clock.now().isoformat。Repository 支持同 item_type 更新（唯一约束保证不重复插入）。seed_database 幂等追加 5 条 BR-003 / BR-004 规则（CHINESE_BOOK 20/5000、FOREIGN_BOOK 50/5000、CHINESE_MAGAZINE 10/5000、FOREIGN_MAGAZINE 20/5000、THESIS 50/5000）。repos/__init__ 再导出抽象 FineRuleRepository 以通过 H.4 import 校验。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

pytest 151 passed（126 既有 + 25 新增：unit/domain/policy/test_fine_rule 9、unit/domain/service/test_fine_calculator 10、integration/repositories/test_fine_rule_repository 6；原占位测试 1 被替换）；4 项 grep/import/status 自检通过（H.2 src/domain 无 fastapi、H.3 policy/service/fine_rule_repository 无 date.today/datetime.now、H.4 抽象 FineRuleRepository 可导入、H.5 FineCalculator 可导入）。

### Git 提交

待提交（用户确认中，尚未 commit）。

---

## 第 40 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

编码实现（T-06 读者与借阅证管理：首个应用服务 + Controller + DTO + 错误处理器 + 依赖注入）

### 输入 Prompt 摘要

实现 T-06：ReaderService.register（reader_no 唯一性 → ReaderFactory 构造 → 单事务持久化）与 CardService.issue_card（require_role(SYSTEM_ADMIN) → 加载 Reader → 无有效证判定 BR-001 → 生成唯一 card_no（CARD+4 位年份+6 位序号，序号用 reader_id）→ BorrowCard.issue(ACTIVE) → 持久化）；新建 PermissionDeniedError(Exception) 独立异常（不继承 DomainError，07-architecture §5.1）；get_session 经 @lru_cache 全局唯一 Engine；get_operator 解析 X-User-Id/Librarian-Id/Admin-Id → (id, role)，多身份 → 400 AMBIGUOUS_IDENTITY、无身份 → 403；require_role 双重校验守卫；error_handlers 统一映射（details.reason 优先作 code：DUPLICATE_KEY/AMBIGUOUS_IDENTITY/ACTIVE_CARD_EXISTS + 默认 code；未捕获 → 500 INTERNAL_ERROR 先 log）；响应 DTO 用领域枚举、请求 DTO 枚举用 str（Pydantic 枚举默认 422，故应用服务层转换）。

### Agent 修改文件

- `src/application/errors.py`（新建，PermissionDeniedError 独立异常）
- `src/application/__init__.py`（re-export PermissionDeniedError + 两个 Service）
- `src/application/reader_service.py`（新建，ReaderService）
- `src/application/card_service.py`（新建，CardService）
- `src/api/schemas/reader.py`（新建，RegisterReaderRequest / ReaderView）
- `src/api/schemas/card.py`（新建，IssueCardRequest / CardView）
- `src/api/schemas/__init__.py`（追加 DTO 导出 + 项目约定注释）
- `src/api/routers/reader.py`（新建，reader Controller）
- `src/api/routers/card.py`（新建，card Controller）
- `src/api/routers/__init__.py`（导出 reader_router / card_router）
- `src/api/dependencies.py`（替换占位：get_session / get_clock / get_operator / require_role）
- `src/api/error_handlers.py`（替换占位：异常 → 统一响应体）
- `src/main.py`（装配 router 与 error_handlers，title="Library Management System"）
- `tests/integration/api/__init__.py`、`conftest.py`、`test_reader_api.py`、`test_card_api.py`（新建）

### 输出摘要

T-06 完成：首个应用服务层落地，事务边界在应用服务（_base.persist 仅 flush，服务显式 commit/rollback；经核实 persist 的 flush 会触发 Session 自动开启事务，故采用显式 commit 而非 with session.begin()，避免 InvalidRequestError）。Controller 仅做 DTO 语法校验 + 调用单一服务方法 + 序列化，无业务分支、无 Repository 直访、无 SQL。PermissionDeniedError 独立定义（非 DomainError 子类，07-architecture §5.1）。card_no 格式 CARD+4 位年份+6 位序号（如 CARD2026000001），序号取 reader_id，注销重办冲突时追加 "-N" 重试。统一错误响应优先取 details.reason 作业务 code（DUPLICATE_KEY / AMBIGUOUS_IDENTITY / ACTIVE_CARD_EXISTS），无 reason 回退默认 code；未捕获异常 → 500 INTERNAL_ERROR 并先 log。请求 DTO 枚举用 str、响应 DTO 用领域枚举（Pydantic 枚举默认 422 与"语法错误返回 400"冲突，故应用层转换）。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

pytest 161 passed（151 既有 + 10 新增：tests/integration/api/test_reader_api 4、test_card_api 6）；4 项 grep/import 自检通过（H.2 src/domain 无 fastapi、H.3 repositories 无 session.commit/rollback、H.4 routers 无 status/limit/overdue 业务分支、H.5 git status 仅允许文件变动 + 19-ai-usage-log.md）。

### Git 提交

待提交（用户确认中，尚未 commit）。

---

## 第 41 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

编码实现（T-07 图书标题与馆藏管理：CatalogService + CatalogController + DTO）

### 输入 Prompt 摘要

实现 T-07：CatalogService.create_title（require_role(LIBRARIAN|SYSTEM_ADMIN) → 构造 BookTitle（id=None, deleted=False）→ 单事务持久化）；add_item（require_role → 加载 BookTitle（不存在 → EntityNotFoundError）→ item_type 与标题一致校验 → language 与 item_type 一致性校验（THESIS 不需要 language）→ barcode 全局唯一（DUPLICATE_KEY）→ LibraryItemFactory 按 item_type 构造 Book/Magazine/Thesis（初始 AVAILABLE）→ 持久化）；search_titles（require_role(READER|LIBRARIAN|SYSTEM_ADMIN) → find_by_keyword → 逐标题 find_available_by_title 统计 available_count）；TitleView 采用方案 A（不含 status）；Controller 仅做 str→枚举类型转换与序列化，无业务分支。

### Agent 修改文件

- `src/application/catalog_service.py`（新建，CatalogService）
- `src/application/__init__.py`（追加 CatalogService 导出）
- `src/api/schemas/catalog.py`（新建，CreateTitleRequest / TitleView / AddItemRequest / ItemView / TitleSearchResult / TitleListView）
- `src/api/schemas/__init__.py`（追加编目 DTO 导出）
- `src/api/routers/catalog.py`（新建，catalog Controller：POST /api/v1/titles、POST /api/v1/titles/{id}/items、GET /api/v1/titles）
- `src/api/routers/__init__.py`（导出 catalog_router）
- `src/main.py`（装配 catalog_router）
- `tests/integration/api/test_catalog_api.py`（新建，14 条用例）

### 输出摘要

T-07 完成：CatalogService 落地（事务边界在应用服务，save → session.commit，异常 rollback 后重抛）。Controller 仅做 DTO 语法校验 + str→枚举类型转换 + 调用单一服务方法 + 序列化，无业务规则判断（满足 H.4 grep 约束）；业务校验（item_type 一致性、language 一致性、barcode 唯一、权限）全部在应用服务层。TitleView 与 TitleSearchResult 不含 status 字段（采用方案 A）。

规格不一致记录：发现 14-api-spec.md §2.9 与 05-domain-model.md §3.5 存在 BookTitle status 字段的不一致（已采用方案 A：TitleView 不含 status），以及 T-07 Prompt 的 test 12 举例数值笔误（已在测试中调整数据匹配）。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

pytest 175 passed（161 既有 + 14 新增：tests/integration/api/test_catalog_api 14）；4 项 grep/import 自检通过（H.2 src/domain 无 fastapi、H.3 repositories 无 session.commit/rollback、H.4 routers 无 status/limit/exists/count 业务分支、H.5 git status 仅允许文件变动）。

### Git 提交

[master 2061cd2] complete T-07 catalog management（8 files changed, 594 insertions(+), 3 deletions(-)）。

---

## 第 42 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

编码实现（T-08 办理借书：LendingEligibility 领域服务 + CirculationService.borrow_book + 借书 Controller + DTO）

### 输入 Prompt 摘要

实现 T-08：LendingEligibility 纯函数领域服务（check(reader, card, loans, policy, today) 顺序校验 ①借阅证可借 card.is_borrowable() ②额度未超 policy.within_limit(reader.current_loan_count(loans)) ③无超期未还 reader.has_overdue(loans, today)，返回 EligibilityResult(allowed, reason, details)，不抛异常，由调用方转异常）；CirculationService.borrow_book（require_role(LIBRARIAN|SYSTEM_ADMIN) → 加载 Reader/有效证/副本/该读者 ACTIVE Loan/BorrowPolicy → LendingEligibility.check 转抛具体异常 → 副本 status 非 AVAILABLE 抛 ItemNotAvailable → Loan.create（due_date=today+policy.loan_days）→ item.mark_borrowed → 单事务 try_mark_borrowed 先、loan_repo.save 后、commit；try_mark_borrowed 返回 False 抛 ConcurrencyConflictError → rollback；规则缺失 ConfigurationError）；Controller POST /api/v1/loans 仅做 DTO 语法校验 + str→枚举转换 + 调用单一服务方法 + 序列化；LoanView.item_barcode 取自请求体 barcode。

### Agent 修改文件

- `src/domain/service/lending_eligibility.py`（新建，纯函数领域服务：EligibilityResult + LendingEligibility.check）
- `src/domain/service/__init__.py`（追加 LendingEligibility 导出）
- `src/application/circulation_service.py`（新建，CirculationService.borrow_book）
- `src/application/__init__.py`（追加 CirculationService 导出）
- `src/api/schemas/circulation.py`（新建，BorrowRequest / LoanView）
- `src/api/schemas/__init__.py`（追加借书 DTO 导出）
- `src/api/routers/circulation.py`（新建，借书 Controller：POST /api/v1/loans）
- `src/api/routers/__init__.py`（导出 circulation_router）
- `src/main.py`（装配 circulation_router）
- `src/api/error_handlers.py`（扩展 4 个业务异常码：CARD_NOT_ACTIVE / BORROW_LIMIT_EXCEEDED / OVERDUE_LOAN_EXISTS / ITEM_NOT_AVAILABLE）
- `tests/unit/domain/service/test_lending_eligibility.py`（新建，5 条纯函数单测）
- `tests/integration/api/test_circulation_api.py`（新建，9 条 API 集成测试，含并发用例）

### 输出摘要

T-08 完成：

- LendingEligibility 纯函数领域服务（三项校验：证 → 额度 → 超期），不依赖 Repository/Session/Clock，可脱离 Web 框架单测；check 返回 EligibilityResult，由 CirculationService 按 reason 转抛具体领域异常。
- CirculationService.borrow_book：单事务（try_mark_borrowed 先、loan_repo.save 后、commit；异常 rollback 后重抛），try_mark_borrowed 状态条件 UPDATE 失败即抛 ConcurrencyConflictError（BR-015）；权限校验在应用服务层（BR-016）。
- 4 处偏离（均合理，已与用户确认）：
  ① `error_handlers.py` 扩展：新增 CARD_NOT_ACTIVE / BORROW_LIMIT_EXCEEDED / OVERDUE_LOAN_EXISTS / ITEM_NOT_AVAILABLE 四个业务码（BorrowLimitExceeded 类映射置于 BusinessRuleViolation 之前；其余 3 个 reason 计入 `_SPECIAL_REASONS`）。理由：规格测试要求独立 409 code，而 `BorrowLimitExceeded` 的 `details` 无 `reason`（其定义在禁改的 `src/domain/common/errors.py`）。
  ② 并发测试用线程 + Barrier 直调 Service：Starlette TestClient 的 portal 会串行化 HTTP 请求，无法真实并发复现竞争，故两个线程直接调用 CirculationService（各独立 session，落在独立文件库），并用 monkeypatch + Barrier 让两线程都到达 try_mark_borrowed 的状态条件更新点后再同时放行，确定性触发 CONCURRENCY_CONFLICT，且 DB 中该副本恰有 1 条 ACTIVE Loan。
  ③ `try_mark_borrowed(item.id)` 省略 expected_version：LibraryItem 领域实体未暴露 version（禁改 domain/model），传 None 跳过版本校验，并发安全仍由状态条件 UPDATE 保证。
  ④ 先 try_mark_borrowed 再 loan_repo.save：若并发冲突，Loan 尚未落库，回滚代价更小。

### 人工审查结果

用户验证通过（T-08 验证通过，四处偏离均合理）。

### 测试结果

pytest 189 passed（175 既有 + 14 新增：tests/unit/domain/service/test_lending_eligibility 5、tests/integration/api/test_circulation_api 9）；5 项 grep/import 自检通过（H.2 src/domain 无 fastapi、H.3 repositories 无 session.commit/rollback、H.4 routers/circulation.py 无 status/limit/exists/count/overdue 业务分支、H.5 circulation_service 含 require_role/PermissionDeniedError、H.6 git status 仅允许文件 + 19-ai-usage-log.md 变动）。

### Git 提交

待本次 commit（complete T-08 borrow book use case）。

---

## 第 43 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

编码实现（T-10 预约图书：ReservationQueue 领域服务 + ReservationService.create_reservation + 预约 Controller + DTO）

### 输入 Prompt 摘要

实现 T-10：ReservationQueue 纯函数领域服务（enqueue 顺序校验 ①标题无 AVAILABLE 副本（BR-008）②该读者有效预约 WAITING/READY < 3（BR-011）③同标题无重复有效预约（Q6）；allocate 队首 WAITING→READY（保留期 3 天）且副本→RESERVED；next_in_line 返回 FIFO 队首；release_expired 取消过期 READY 并释放给下一位 WAITING）；ReservationService.create_reservation（require_role(READER|LIBRARIAN|SYSTEM_ADMIN) → 数据归属校验 FORBIDDEN_DATA_ACCESS（BR-016）→ 加载 Reader/有效证/标题/有效预约 → Repository 聚合查可用性 → enqueue → 单事务 save+commit）；Controller POST /api/v1/reservations 仅做 DTO 语法校验 + 身份解析 + 调用单一服务方法 + 视图层排队位次计算。

### Agent 修改文件

- `src/domain/service/reservation_queue.py`（新建，纯函数领域服务：ReservationQueue）
- `src/domain/service/__init__.py`（追加 ReservationQueue 导出）
- `src/application/reservation_service.py`（新建，ReservationService.create_reservation）
- `src/application/__init__.py`（追加 ReservationService 导出）
- `src/api/schemas/reservation.py`（新建，ReserveRequest / ReservationView）
- `src/api/schemas/__init__.py`（追加预约 DTO 导出）
- `src/api/routers/reservation.py`（新建，预约 Controller：POST /api/v1/reservations）
- `src/api/routers/__init__.py`（导出 reservation_router）
- `src/main.py`（装配 reservation_router）
- `src/api/error_handlers.py`（扩展 ReservationNotAllowed → 409 RESERVATION_NOT_ALLOWED）
- `tests/unit/domain/service/test_reservation_queue.py`（新建，9 条纯函数单测）
- `tests/integration/api/test_reservation_api.py`（新建，9 条 API 集成测试，覆盖 H.1~H.9）

### 输出摘要

T-10 完成：

- ReservationQueue 纯函数领域服务（enqueue/next_in_line/allocate/release_expired），不依赖 Repository/Session/Clock，可脱离 Web 框架单测。
- ReservationService.create_reservation：单事务（save → commit；异常 rollback 后重抛）；数据归属校验在应用服务层（BR-016）；权限校验 require_role。
- 偏离（已与用户确认计划，待验证）：
  ① `error_handlers.py` 扩展：ReservationNotAllowed → (409, RESERVATION_NOT_ALLOWED)，保留 details.reason（参照 T-08 偏离 ① 先例；allow-list 未列出，但 test H.2 要求该 code）。
  ② spec E「READER 忽略请求体 reader_id」与 test H.8「reader_id≠operator_id → 403」冲突：按 test H.8 + spec C 裁决——READER 时若给出 reader_id 则校验其等于 operator_id，否则默认取 operator_id。
  ③ 管理员缺失 reader_id：无对应测试，为与项目统一错误体一致，抛 ValidationError → 400 VALIDATION_FAILED（非 spec 字面的 422）。
  ④ 调用方注入数据模式（因 book_title_mapper 按 D-修正3 不 eager-load items/reservations 集合）：`allocate(title, reservations, item, now)`、`release_expired(title, reservations, now)`、`next_in_line(reservations)` 均改为由调用方注入 `reservations` 列表（与 enqueue 一致），以避免集成路径下 `title.reservations` 恒为空导致 allocate 永远返回 None / release_expired 永远返回 []（BR-009/010 永不生效）；同时 enqueue 的可用性判定 likewise 由 ReservationService 经 `LibraryItemRepositoryImpl.find_available_by_title` 做 SQL 聚合判定（BR-008），enqueue 的 `has_available_item` 仍服务于纯函数单测。

### 人工审查结果

待人工审查（尚未审查）。

### 测试结果

pytest 207 passed（189 既有 + 18 新增：tests/unit/domain/service/test_reservation_queue 9、tests/integration/api/test_reservation_api 9）；4 项 grep/import 自检通过（H.2 src/domain 无 fastapi、H.3 repositories 无 session.commit/rollback、H.4 reservation_queue.py 纯领域服务无 self./session/repository/clock、H.5 reservation_service 含 require_role/PermissionDeniedError 且 git status 仅允许文件 + 19-ai-usage-log.md 变动）。

### Git 提交

待提交（用户确认中，尚未 commit）。

---

## 第 44 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

编码实现（T-09 办理还书：CirculationService.return_book + FineRecord 生成 + 预约到书分配 + 还书 Controller/DTO）

### 输入 Prompt 摘要

实现 T-09：CirculationService.return_book（require_role(LIBRARIAN|SYSTEM_ADMIN) → 加载 Loan（不存在 EntityNotFoundError）→ 已 RETURNED 抛 BusinessRuleViolation reason=LOAN_ALREADY_RETURNED → 加载副本 loan.item_id（不存在 EntityNotFoundError）→ 数据归属校验 loan.reader_id==reader_id 否则 PermissionDeniedError → loan.return_item(today, operator_id)（借阅证冻结/注销仍允许，BR-012，还书经办人不落库）→ 逾期 days=loan.overdue_days(today)，days>0 时 fine_rule_repo.get_by_item_type(item.item_type()) 缺失则 ConfigurationError，FineCalculator.calculate(loan, today, rule) 非 None 则构造 FineRecord(UNPAID) → item.mark_available() 上架 → ReservationQueue.allocate(title, reservations, item, now) 到书分配（None→AVAILABLE，非 None→分配者 READY 且 item RESERVED）→ 单事务 loan_repo.save/fine_record_repo.save/reservation_repo.save/item_repo.save/commit，异常 rollback）；Controller POST /api/v1/loans/{loan_id}/return 仅做 DTO 校验 + 调用单一服务方法 + 序列化（item_disposition=AVAILABLE 或 RESERVED_TO:reader_id，fine_amount=float(fine_record.amount.as_yuan()) 否则 0.0）；error_handlers 扩展 LOAN_ALREADY_RETURNED 业务码。

### Agent 修改文件

- `src/application/circulation_service.py`（追加 return_book 方法，构造器扩展 title/reservation/fine_rule/fine_record 仓库；不改 borrow_book）
- `src/api/schemas/circulation.py`（追加 ReturnRequest / ReturnView）
- `src/api/routers/circulation.py`（追加 POST /{loan_id}/return 端点）
- `src/api/error_handlers.py`（扩展 LOAN_ALREADY_RETURNED 业务码：加入 `_SPECIAL_REASONS`）
- `src/infrastructure/orm_models/library_item.py`（修正 CHECK 约束：status IN (…) 由 'AVAILABLE','BORROWED','LOST','DISCARDED' 改为 'AVAILABLE','BORROWED','RESERVED','UNAVAILABLE'）
- `tests/integration/api/test_circulation_api.py`（追加 8 个还书集成用例：未超期/超期/封顶/重复归还/不存在/读者角色越权/到书分配 FIFO/BR-012 冻结证归还；_create_item 现返回 tid）

### 输出摘要

T-09 完成：

- CirculationService.return_book：单事务（loan/fine/reservation/item 依次 save → commit；异常 rollback 后重抛）；逾期罚款经 FineCalculator 纯函数计算，封顶由 Money.capped 保证（BR-004）；权限与数据归属校验在应用服务层（BR-016）。
- 到书分配复用 T-10 ReservationQueue.allocate（调用方注入 reservations 列表），分配成功则将队首 WAITING 预约置 READY（保留期 3 天）且副本置 RESERVED，否则副本回到 AVAILABLE。
- 偏离（已与用户裁决，选 A）：
  ① `error_handlers.py` 扩展 LOAN_ALREADY_RETURNED：BusinessRuleViolation(details={"reason":"LOAN_ALREADY_RETURNED"}) 映射 409 code=LOAN_ALREADY_RETURNED，加入 `_SPECIAL_REASONS`（同 T-08 CARD_NOT_ACTIVE 先例）。
  ② 归还时先 `item.mark_available()` 再 `allocate` 的状态机前置修正：allocate 内部 `item.mark_reserved()` 要求状态为 AVAILABLE，而归还时 item 为 BORROWED，故必须先 mark_available 再 allocate（两分支最终状态一致：无预约→AVAILABLE、有预约→RESERVED），仅为满足 LibraryItem 状态机前置条件，不改变任何业务规则。
- 基线缺陷修正（用户裁决选 A，属「代码实现回归 specs」而非「修改 baseline specs」）：T-03a 实现的 library_items.status CHECK 约束用了 specs 不存在的 LOST/DISCARDED（仅 CardStatus 用 LOST），缺少 specs 要求的 RESERVED/UNAVAILABLE，导致 T-09/T-10 集成路径下 RESERVED 持久化失败（500 CHECK constraint failed）。已修正为与 ItemStatus 枚举（13-database-design.md §2.6、05-domain-model.md §6.1）一致的 'AVAILABLE','BORROWED','RESERVED','UNAVAILABLE'。全仓库审计确认 LOST 仅出现在 CardStatus 语境、DISCARDED 仅此一处，副本语境下无残留。建议 T-13 时全盘核查其他表 CHECK 约束与 specs 的一致性。

### 人工审查结果

待人工审查（用户已裁决基线 CHECK 修正选 A）。

### 测试结果

pytest 217 passed（209 既有 + 8 新增还书集成用例：tests/integration/api/test_circulation_api 8）；4 项 grep/import 自检通过（H.2 src/domain 无 fastapi、H.3 repositories 无 session.commit/rollback、H.4 routers/circulation.py 无 status/limit/overdue/available 业务分支、H.5 git status 仅允许文件 + 19-ai-usage-log.md 变动）。

### Git 提交

待提交（用户确认中，尚未 commit）。

---

## 第 45 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

编码实现（T-11 查询借阅信息 UC-013 + 未缴罚款查询 FR-015 查询部分：CirculationService.list_loans + FineService.list_unpaid + 查询 Controller/DTO + 罚款查询 router）

### 输入 Prompt 摘要

实现 T-11（只读场景）：CirculationService.list_loans（require_role(READER|LIBRARIAN|SYSTEM_ADMIN) → 数据归属：READER 取自身或他人→PermissionDeniedError、LIBRARIAN/ADMIN reader_id 必填否则 ValidationError(400) → 加载 Reader（不存在 EntityNotFoundError）→ loan_repo.find_by_reader 取全部状态 → 逐条 find_by_loan 关联 FineRecord 与 LibraryItem.barcode，返回 list[tuple[Loan,str,FineRecord|None]]，无事务）；FineService.list_unpaid（require_role(LIBRARIAN|SYSTEM_ADMIN) → 加载 Reader → fine_record_repo.find_unpaid_by_reader）；Controller GET /api/v1/loans/readers/me/loans 与 GET /api/v1/loans?reader_id=、罚款 GET /api/v1/fines?reader_id=；新增 LoanSummaryView/LoanListView（偏离②选乙：与借书 LoanView 字段集正交）与 FineView/FineListView；偏离①新增 LoanRepository.find_by_reader（接口+实现）。

### Agent 修改文件

- `src/domain/repository/loan_repository.py`（偏离①：追加 find_by_reader 抽象方法）
- `src/infrastructure/repositories/loan_repository.py`（偏离①：实现 find_by_reader，按 reader_id 查全部 status）
- `src/application/circulation_service.py`（追加 list_loans，追加 ValidationError 导入；不改 borrow_book/return_book）
- `src/application/fine_service.py`（新建，FineService.list_unpaid）
- `src/application/__init__.py`（追加 FineService 导出）
- `src/api/schemas/circulation.py`（追加 LoanSummaryView / LoanListView）
- `src/api/schemas/fine.py`（新建，FineView / FineListView）
- `src/api/schemas/__init__.py`（追加 LoanSummaryView/LoanListView/FineView/FineListView 导出）
- `src/api/routers/circulation.py`（追加 GET /readers/me/loans 与 GET "" 查询端点）
- `src/api/routers/fine.py`（新建，GET "" 罚款查询）
- `src/api/routers/__init__.py`（导出 fine_router）
- `src/main.py`（装配 fine_router）
- `tests/integration/api/test_query_api.py`（新建，9 条集成测试：本人查询/读者查他人 403/馆员查指定/空列表/超期标记/关联罚款/罚款查询 200/读者查罚款 403/读者不存在 404）

### 输出摘要

T-11 完成（只读场景，无写事务、无 commit）：

- CirculationService.list_loans：权限与数据归属校验在应用服务层（BR-016）；返回读者全部 Loan（含在借与已归还历史），逐条关联 FineRecord 与副本 barcode。
- FineService.list_unpaid：仅 LIBRARIAN/SYSTEM_ADMIN 可查，返回某读者 UNPAID 罚款。
- 偏离裁决（用户已批准）：
  ① 新增 find_by_reader（T-02c 接口缺陷修复，非 specs 修改）：FR-013/UC-013/09-design-model §3.4 均要求"含在借与已归还历史"，而 T-02c 接口设计缺该方法，属实现缺陷；修正方向同 T-09 修正 library_items CHECK 约束（代码回归 specs，不改 baseline specs）。修正范围：领域接口 + 实现均按 reader_id 查询且不过滤 status。
  ② LoanView 与 LoanSummaryView 分离（选乙）：14-api-spec §2.4（借书响应含 operator_id）与 §2.7（查询响应含 borrowed_at/returned_at/is_overdue/fine_*）字段集本质正交，扩展单一视图会污染 API 契约；故保留借书 LoanView 不动，新增查询专用 LoanSummaryView/LoanListView。
- 建议 T-13 全盘核查所有 Repository 接口是否覆盖 specs 用例需求（如本任务的 find_by_reader 即 T-02c 遗漏）。

### 人工审查结果

待人工审查（用户已裁决两偏离）。

### 测试结果

pytest 226 passed（217 既有 + 9 新增查询集成用例：tests/integration/api/test_query_api 9）；4 项 grep/import 自检通过（H.2 src/domain 无 fastapi、H.3 repositories 无 session.commit/rollback、H.4 routers/fine.py 与 routers/circulation.py 无 Repository/session 直接访问、H.5 test_borrow_success 未修改且仍通过、git status 仅允许文件 + 19-ai-usage-log.md 变动）。

### Git 提交

待提交（用户确认中，尚未 commit）。

---

## 第 46 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

编码实现（T-12 管理员权限：PolicyService 规则维护 + AdminService 添加图书管理员 + FineService.calculate 手动结算）

### 输入 Prompt 摘要

实现 T-12（含写权限场景）：PolicyService.save_borrow_policy/save_fine_rule（require_role(SYSTEM_ADMIN) → 参数校验 → repo.save + commit；金额以分计，Service 只收 cents）；AdminService.add_librarian（require_role(SYSTEM_ADMIN) → staff_no 唯一校验(DUPLICATE_KEY) → 创建 Librarian → repo.save + commit）；FineService.calculate（append，不改 list_unpaid；require_role(LIBRARIAN|ADMIN) → 加载 Loan(缺 EntityNotFoundError) → 未归还 BusinessRuleViolation(LOAN_NOT_RETURNED) → find_by_loan 幂等 → 取 FineRule(缺 ConfigurationError) → FineCalculator.calculate → None 返回 None，否则生成 FineRecord(UNPAID)+commit）；Controller：policy.py PUT /borrow-rules 与 /fine-rules（元→分仅在此转换）、admin.py POST ""、fine.py POST /calculate（None→204）；偏离③ error_handlers 加 LOAN_NOT_RETURNED；偏离④ 新建 LibrarianRepository 接口+实现。

### Agent 修改文件

- `src/domain/repository/librarian_repository.py`（偏离④：新增 LibrarianRepository 抽象接口 get_by_staff_no/save）
- `src/infrastructure/repositories/librarian_repository.py`（偏离④：实现，复用 staff_mapper，created_at 经 Clock 注入）
- `src/application/policy_service.py`（新建，规则维护写事务）
- `src/application/admin_service.py`（新建，添加管理员写事务）
- `src/application/fine_service.py`（追加 calculate，保留 list_unpaid）
- `src/application/__init__.py`（追加 PolicyService / AdminService 导出）
- `src/api/schemas/policy.py`（新建，SaveBorrowPolicyRequest/BorrowPolicyView/SaveFineRuleRequest/FineRuleView）
- `src/api/schemas/admin.py`（新建，AddLibrarianRequest/LibrarianView）
- `src/api/schemas/fine.py`（追加 CalculateFineRequest / CalculateFineResponse）
- `src/api/schemas/__init__.py`（追加导出）
- `src/api/routers/policy.py`（新建，PUT /borrow-rules 与 /fine-rules，元→分转换仅此）
- `src/api/routers/admin.py`（新建，POST ""）
- `src/api/routers/fine.py`（追加 POST /calculate）
- `src/api/routers/__init__.py`（导出 policy_router / admin_router）
- `src/main.py`（装配 policy_router / admin_router）
- `src/api/error_handlers.py`（偏离③：_SPECIAL_REASONS 加 LOAN_NOT_RETURNED）
- `tests/integration/api/test_policy_api.py`（新建，7 条）
- `tests/integration/api/test_admin_api.py`（新建，3 条）
- `tests/integration/api/test_fine_calculate_api.py`（新建，5 条）

### 输出摘要

T-12 完成（规则维护/添加管理员/手动结算均为写事务，save+commit、异常 rollback 重抛）：

- PolicyService：规则维护权限与参数校验在应用服务层（BR-016）；金额内部以分计，元→分转换只在 policy.py Controller 完成（Money.from_yuan）。
- AdminService：添加管理员，staff_no 唯一性校验（命中 → 400 DUPLICATE_KEY）；新建 Librarian 经 LibrarianRepository 持久化（偏离④）。
- FineService.calculate：未归还 Loan 拒绝结算（LOAN_NOT_RETURNED→409）；find_by_loan 幂等（已存在直接返回）；None（未超期）由 Controller 回 204 No Content（14-api-spec 未定义，本条目决策，不改 specs）。
- 偏离裁决（用户已批准）：
  ③ error_handlers _SPECIAL_REASONS 加 "LOAN_NOT_RETURNED"（同 T-08/T-09 先例，使 409 code=LOAN_NOT_RETURNED），并在允许文件清单追加 error_handlers.py。
  ④ LibrarianRepository 方案 A（新建领域接口 + 基础设施实现）：T-03b 仅实现 9 个 Repository，漏覆盖 Librarian（UC-004 需要），属实现缺陷；领域实体/ORM/mapper 均已就绪，仅缺 Repository 一环，与 T-09/T-11 同类；方案 B（session.add）会绕过分层违反 NFR-001，故不选。
- H.5 自检说明：grep from_yuan 命中 money.py（定义）与 policy.py（唯一转换点）；Service/Repository 层均不使用，符合"元→分转换仅在 Controller"约束。

### 人工审查结果

待人工审查（用户已裁决两偏离）。

### 测试结果

pytest 241 passed（226 既有 + 15 新增：test_policy_api 7、test_admin_api 3、test_fine_calculate_api 5）；5 项自检通过（H.2 src/domain 无 fastapi、H.3 repositories 无 session.commit/rollback、H.4 routers/policy.py/admin.py/fine.py 无 Repository/session 直接访问、H.5 from_yuan 仅 money.py 定义 + policy.py 使用、git status 仅允许文件 + 19-ai-usage-log.md 变动）。

### Git 提交

待提交（用户确认中，尚未 commit）。

---

## 第 47 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

测试完善（T-13：覆盖 specs/15-test-plan.md 的 TC-001~TC-018，补充集成测试层缺失项）

### 输入 Prompt 摘要

实现 T-13 阶段 1 覆盖分析 + 阶段 2 补充测试：先输出 TC-001~TC-018 覆盖矩阵（单元 8 + 集成 10），结论 TC-015 缺规则缺失回滚、TC-018 集成触发缺失、TC-014 分散覆盖；阶段 2 按用户裁决：① TC-015 规则缺失回滚 → test_fine_calculate_api 追加 test_calculate_rule_not_configured_rolls_back（删 CHINESE_BOOK 规则 → 500 RULE_NOT_CONFIGURED + 回滚无罚款）；② TC-014 权限矩阵 → 新建 test_permission_matrix.py 参数化覆盖所有端点越权 + 无身份头 + 多身份头冲突；③ TC-018 持久化集成（采纳裁决 1 变体）→ 新建 test_reservation_release.py 验证 release_expired 经真实 SQLite 落 READY(expired)+WAITING → 加载 → 领域处理 → 持久化 → CANCELLED + 下一位 READY + 无罚款；TC-001/TC-002 按裁决 2 不补纯 mock 单测（集成端到端已覆盖，属有意层级提升）。遗留项：BR-010 release_expired 在 src 中无调用入口（14-api-spec 未定义端点）。

### Agent 修改文件

- `tests/integration/api/test_fine_calculate_api.py`（追加 test_calculate_rule_not_configured_rolls_back，TC-015 规则缺失回滚）
- `tests/integration/api/test_permission_matrix.py`（新建，TC-014 参数化权限矩阵 14 例）
- `tests/integration/repositories/test_reservation_release.py`（新建，TC-018 保留期超时释放持久化集成）

### 输出摘要

T-13 补充测试完成（仅改动 tests/，未触动 src/）：

- TC-015：补「FineRule 未配置 → 结算返回 500 RULE_NOT_CONFIGURED 且事务回滚、不产生罚款记录」集成断言。
- TC-014：新增参数化权限矩阵，集中覆盖借书/办证/规则维护/查询他人/添加管理员/罚款查询与结算/编目/冒用预约等越权路径 + 缺失身份头(403) + 多身份头冲突(400 AMBIGUOUS_IDENTITY)。
- TC-018：新增持久化层集成测试，验证 ReservationQueue.release_expired 经真实 SQLite 的「领域逻辑 + 持久化闭环」（READY 超时 → CANCELLED、下一位 WAITING → READY 且保留期 +3 天、mapper 回读一致、无罚款）；集成触发入口仍为遗留项。
- TC-001/TC-002：维持既有集成测试覆盖（端到端 HTTP，比计划的单元测试层更完整），属有意的层级提升，非遗漏。
- 覆盖结论：TC-001~TC-018 全部有对应测试（TC-016 并发断言完整；TC-018 领域 + 持久化已覆盖，仅 HTTP 触发入口缺失）。

### 人工审查结果

待人工审查（T-13 补充测试，用户尚未给出审查意见）。

### 测试结果

pytest 257 passed（242 既有 + 15 新增：test_fine_calculate_api 1、test_permission_matrix 14 个参数化用例、test_reservation_release 1）；自检：git status 仅 tests/ 三文件 + 19-ai-usage-log.md 变动，未触动 src/ 与 specs/ 基线。

### Git 提交

待提交（用户确认中，尚未 commit）。

---

## 第 48 次使用

### 使用工具

CodeBuddy（IDE 内置 AI 编码助手）

### 使用阶段

文档生成（README）+ 实现缺口补齐（seed 入口）

### 输入 Prompt 摘要

生成项目 `README.md`：先输出实现计划（12 节大纲）交用户审查，用户裁决「章节大纲以用户原 12 节为准」（补回核心用例、UML 文档说明、遗留问题三节），并裁决「为 `src/infrastructure/seed.py` 补 `__main__` 入口使 `python -m src.infrastructure.seed` 可执行」（性质等同 T-09/T-11/T-12 的「补齐 T-01 实现缺口」，非修改 baseline specs）。执行流程：①修正 seed.py（仅追加 `if __name__ == "__main__":` 入口，调用 `create_engine_and_session()` 与 `seed_database(engine)`，不改 `seed_database` 逻辑）；②写 README（12 节：项目简介/技术栈/架构说明/目录结构/启动方式/测试方式/核心用例/核心 API 接口清单/UML 文档说明/开发规范与 Agent 使用说明/遗留问题/参考文献），内容逐项核对真实项目结构与 specs；③手动跑 `python -m src.infrastructure.seed` 两次验证可执行且幂等；④记本条目；⑤git status 应仅 README.md + seed.py + 19-ai-usage-log.md。约束：不修改 `specs/**` 基线、不改动其他 src/ 文件。

### Agent 修改文件

- `README.md`（重写，12 节，内容核对真实目录树 / 路由前缀 `/api/v1` / 15 个端点 / 257 passed 测试 / 种子 5+5 条）
- `src/infrastructure/seed.py`（追加 `__main__` 入口；`seed_database` 逻辑未改，属 T-01 占位缺口补齐）
- `specs/19-ai-usage-log.md`（第 48 次记录 + 统计计数 47→48）

### 输出摘要

README 12 节全部基于已核实事实：目录树取自 `list_dir`；8 个路由前缀经 `APIRouter(prefix="/api/v1/...")` grep 确认（实际端点含 `/api/v1`，与 `specs/14-api-spec.md` §1.5 路径一致）；15 个端点取自各路由 `@router.*` 装饰器；测试 257 passed 取自 T-13 结论；种子规则矩阵（BR-002 5 条 + BR-003/BR-004 5 条）取自 `seed.py` 常量。seed.py 偏离：原 T-01 占位仅建表、未提供可执行入口，导致 `python -m src.infrastructure.seed` 此前无副作用，本次补 `__main__` 后变为可写库；已记入「遗留/偏离」并记录于本日志。遗留问题章节如实列出 4 项：①BR-010 `release_expired` 触发入口在 src 中缺失（14-api-spec 未定义端点）；②TC-001/002 层级偏离（集成端到端覆盖，非计划中的单测层）；③`fine_records.created_at` 列长不一致（`String(10)` vs 其它表 `String(19)`）；④删除类接口未实现。

### 人工审查结果

待人工审查（README 草稿经用户裁决章节大纲后由 Agent 落地；seed.py `__main__` 入口经用户明确批准，属 T-01 缺口补齐，非 baseline specs 修改）。

### 测试结果

`python -m src.infrastructure.seed` 连跑两次均输出 `Seed data loaded successfully.`（幂等：已有记录则跳过），确认命令可用；`read_lints` 对 seed.py 无错误；全量 `pytest` 此前 T-13 结论为 257 passed（本次仅改文档与 seed 入口，未新增/改动测试用例，未重跑全量）。`git status` 预期仅 README.md + src/infrastructure/seed.py + specs/19-ai-usage-log.md 变动。

### Git 提交

待提交（用户确认中，尚未 commit）。

---

## 附录：使用统计

| 项 | 值 |
| --- | --- |
| 累计使用次数 | 48 |
| 涉及阶段 | 项目初始化（1）、需求分析（6）、UML建模（10）、架构设计（6）、详细设计（1）、接口设计（1）、测试设计（1）、基线化（1）、编码实现（13）、文档生成（1） |
| Agent 生成/修改文件 | `specs/01-clarifying-questions.md`、`specs/constitution.md`、`specs/02-requirements.md`、`specs/03-use-cases.md`、`specs/04-use-case-model.puml`、`specs/05-domain-model.md`、`specs/06-domain-class-diagram.puml`、`specs/07-architecture.md`、`specs/08-package-diagram.puml`、`specs/09-design-model.md`、`specs/10-sequence-borrow-book.puml`、`specs/11-sequence-return-book.puml`、`specs/12-sequence-reserve-book.puml`、`specs/14-api-spec.md`、`specs/15-test-plan.md`、`specs/16-tasks.md`、`specs/19-ai-usage-log.md`、`pyproject.toml`、`requirements.txt`、`README.md`、`src/**`（分层骨架与基础设施/值对象/枚举/异常/实体与状态机/工厂/Repository 接口/ORM 模型/Mapper/Repository 实现）、`tests/**`（conftest、health 冒烟测试、common/model/factory/repository 单测、infrastructure 集成测试） |
| 人工审查发现问题 | 16 项（前期 3 项；09 设计模型 3 项；10 顺序图 5 项；11 顺序图修订采纳 5 项）。第 26 次生成的 14 API 规格已于第 27 次按人工审查意见修订（新增罚款接口、状态码统一、多 Header 规则、范围声明、还书措辞一致），本修订所采纳问题数并入后续审查统计。第 32 次使用（T-01 骨架）待人工审查，暂无问题记录；第 33 次使用（T-02a 值对象与枚举）待人工审查，暂无问题记录；第 34 次使用（T-02b 实体与状态机）待人工审查，暂无问题记录；第 35 次使用（T-02c 工厂与 Repository 接口）待人工审查，暂无问题记录；第 36 次使用（T-03a ORM 模型与 Mapper）待人工审查，暂无问题记录；第 37 次使用（T-03b Repository 实现）经用户验证通过；第 38 次使用（T-04 借阅规则策略）待人工审查，暂无问题记录；第 39 次使用（T-05 罚款规则策略）待人工审查，暂无问题记录；第 40 次使用（T-06 读者与借阅证管理）待人工审查，暂无问题记录；第 41 次使用（T-07 图书编目管理）经用户验证通过；第 42 次使用（T-08 办理借书）经用户验证通过；第 43 次使用（T-10 预约图书）待人工审查，暂无问题记录；第 44 次使用（T-09 办理还书 + 修正 library_items.status CHECK 基线缺陷）待人工审查，暂无问题记录；第 45 次使用（T-11 查询借阅信息 + 未缴罚款查询）待人工审查，暂无问题记录；第 46 次使用（T-12 管理员权限 + 手动结算罚款）待人工审查，暂无问题记录；第 47 次使用（T-13 测试完善 TC-001~TC-018）待人工审查，暂无问题记录。 |
| 代码与测试 | T-01 分层骨架已生成；T-02a 值对象/枚举/异常已生成；T-02b 实体与状态机已生成（`src/domain/model/**` + 30 个 model 单测）；T-02c 工厂与 Repository 接口已生成（`src/domain/factory.py`、`src/domain/repository/**` + 13 个单测）；T-03a ORM 模型（11 张表）+ Mapper（8 个）已生成，`pytest -v` 84 passed；T-03b 9 个 Repository 实现（`src/infrastructure/repositories/**`）+ 集成测试（`tests/integration/repositories/**` 7 个文件 + test_clock_injection）已生成，承接 T-03a「ORM 不生成时间戳」债务（created_at 由 Repository 经 Clock 注入 ORM 层、逻辑删除过滤、try_mark_borrowed 状态条件更新与乐观锁）；borrow_policy 已于 T-04 落地（BorrowPolicy 策略实体 + policy_mapper + BorrowPolicyRepositoryImpl + BR-002 5 条种子，pytest 125 passed）；fine_rule 已于 T-05 落地（FineRule 策略实体 + FineCalculator 纯函数领域服务 + fine_rule_mapper + FineRuleRepositoryImpl + BR-003/BR-004 5 条种子，pytest 151 passed）；读者与借阅证管理应用服务/Controller/DTO/错误处理器/依赖注入已于 T-06 落地（首个应用服务层，事务边界在应用服务，pytest 161 passed）；图书编目管理应用服务/Controller/DTO 已于 T-07 落地（CatalogService.create_title/add_item/search_titles，TitleView 采用方案 A 不含 status，pytest 175 passed）；办理借书领域服务/应用服务/Controller/DTO 已于 T-08 落地（LendingEligibility 纯函数领域服务 + CirculationService.borrow_book 单事务 + try_mark_borrowed 并发控制，pytest 189 passed）；预约领域服务/应用服务/Controller/DTO 已于 T-10 落地（ReservationQueue 纯函数领域服务 + ReservationService.create_reservation 单事务 + 数据归属校验，pytest 207 passed）；办理还书应用服务/Controller/DTO 与逾期罚款生成/到书分配已于 T-09 落地（CirculationService.return_book 单事务 + FineCalculator 罚款 + ReservationQueue.allocate 到书分配 + 修正 library_items.status CHECK 基线缺陷使 RESERVED 可持久化，pytest 217 passed）；查询借阅信息与未缴罚款查询已于 T-11 落地（CirculationService.list_loans + FineService.list_unpaid + LoanSummaryView/LoanListView + FineView/FineListView + 偏离①新增 LoanRepository.find_by_reader，pytest 226 passed）；管理员权限与手动结算罚款已于 T-12 落地（PolicyService.save_borrow_policy/save_fine_rule + AdminService.add_librarian + FineService.calculate + LibrarianRepository 补齐 T-03b 遗漏 + 偏离③error_handlers 加 LOAN_NOT_RETURNED，pytest 241 passed）；测试完善（TC-001~TC-018 全覆盖）已于 T-13 落地（pytest 257 passed：新增 test_permission_matrix 参数化 14 例、test_fine_calculate_api 补 1 例、test_reservation_release 1 例；遗留 BR-010 release_expired 触发入口在 src 中未实现，14-api-spec 未定义该端点） |
