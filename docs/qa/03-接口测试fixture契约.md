# 接口测试 fixture 契约（给 A 的 T09 / B 的 T13–T21）

| 项 | 内容 |
| --- | --- |
| 文档编号 | `docs/qa/03-接口测试fixture契约.md` |
| 版本 | v1.0 |
| 日期 | 2026-11-29 |
| 作者 | E |
| 读者 | **A（T09 落地 conftest）**、B（T13–T21 用 fixture 写接口测试） |
| 状态 | 契约稿，待 A 在 T09 落地；E 不修改 `tests/**/conftest.py` |

> **边界声明**：`tests/**/conftest.py` 的 MySQL 迁移属于 **A 的 T09**，E 只出契约、不写该文件，避免两人改同一文件冲突。E 负责的是 `docs/qa/02-测试用例表.md` 里的用例逻辑与执行。

---

## 1. 现状（迁移前）

| 位置 | 现状 | 迁移后的问题 |
| --- | --- | --- |
| `tests/conftest.py` | `sqlite:///:memory:` + `StaticPool` + `create_all` | 内存库无 MySQL 方言，生成列/CHECK/事件测不了 |
| `tests/integration/api/conftest.py` | 同上 + `TestClient` + `dependency_overrides` + `FixedClock(2026-10-01)` | 依赖覆盖机制可保留，只需换引擎 |
| `tests/integration/infrastructure/conftest.py` | SQLite 引擎 | 同上 |
| `tests/integration/repositories/conftest.py` | SQLite 引擎 | 同上 |
| 身份传递 | `X-User-Id` / `X-Librarian-Id` / `X-Admin-Id` 头 | T11 已改 JWT，需换 `Authorization: Bearer` |

---

## 2. 契约总则（4 条硬规则）

1. **库名硬断言**：任何 fixture 拿到 Session 后第一件事是校验 `SELECT DATABASE() = 'library_ms_test'`，不等于就立刻 `pytest.exit(..., returncode=2)`。**禁止**让测试跑到 `library_ms`。
2. **每个用例默认回滚**：用例在事务中执行，结束 `rollback()`，不污染后续用例。
3. **时间可控**：一律注入 `FixedClock(date(2026, 10, 1))`，用例内禁止 `datetime.now()` 参与断言。
4. **凭据不出 fixture**：JWT 用 **测试专用密钥 + fixture 现签**，不读取 `.env`、不落盘、不打印。

---

## 3. 必须提供的 fixture（名称与语义固定，B 按此写用例）

| fixture | 作用域 | 返回 | 说明 |
| --- | --- | --- | --- |
| `engine` | function | `Engine` | 指向 `mysql+pymysql://.../library_ms_test`；会话开始执行 `01_schema.sql`，结束 `drop_all` |
| `session` | function | `Session` | 绑定 `engine`，**已开启事务**，用例结束 `rollback` |
| `client` | function | `TestClient` | `dependency_overrides[get_session]→session`、`[get_clock]→FixedClock` |
| `admin_headers` | function | `dict` | `{"Authorization": "Bearer <SYSTEM_ADMIN token>"}` |
| `librarian_headers` | function | `dict` | `LIBRARIAN` token |
| `reader_headers` | function | `dict` | `READER` token（读者按需在用例内指定 `reader_id`） |
| `make_reader` | function | factory | `(reader_no=None, category="UNDERGRADUATE", **kw) -> Reader` |
| `make_card` | function | factory | `(reader_id, status="ACTIVE") -> BorrowCard` |
| `make_title` | function | factory | `(title="…", item_type="CHINESE_BOOK") -> BookTitle` |
| `make_item` | function | factory | `(title_id, status="AVAILABLE", barcode=None) -> LibraryItem` |
| `make_loan` | function | factory | `(reader_id, item_id, due_date=None, status="ACTIVE") -> Loan` |
| `sql` | function | factory | `(statement, params) -> rows`，**原生 SQL 直查**，用于"库中真的写进去了吗"的断言 |
| `raw_conn` | function | `Connection` | 独立连接（自动提交），**仅供并发用例**使用 |

### 3.1 库名断言（A 实现时直接可用）

```python
# tests/conftest.py
import pytest
from sqlalchemy import create_engine, text

TEST_DB = "library_ms_test"

def _assert_test_db(engine):
    with engine.connect() as conn:
        name = conn.execute(text("SELECT DATABASE()")).scalar()
    if name != TEST_DB:
        pytest.exit(f"拒绝执行：当前连接库为 {name!r}，测试只允许 {TEST_DB}", returncode=2)

@pytest.fixture(scope="session")
def engine():
    eng = create_engine(f"mysql+pymysql://.../{TEST_DB}?charset=utf8mb4", pool_pre_ping=True)
    _assert_test_db(eng)
    ...
```

### 3.2 事务隔离（避免"用例互相污染"与"并发用例看不到数据"的矛盾）

```python
@pytest.fixture
def session(engine):
    conn = engine.connect()
    trans = conn.begin()                 # 外层事务
    sess = Session(bind=conn, join_transaction_mode="create_savepoint")
    yield sess
    sess.close()
    trans.rollback()                     # 用例结束全部回滚
    conn.close()
```

> 并发用例（TC-098～TC-101）**不用** `session`，改用 `raw_conn` + 线程各自建连接并真实提交，用例末尾显式清理（`DELETE FROM loans WHERE ...`）。

### 3.3 JWT 凭据

```python
@pytest.fixture
def admin_headers(admin_token):          # token 由 fixture 现签或调 /auth/login 获取
    return {"Authorization": f"Bearer {admin_token}"}
```

- 优先走**真实登录接口**拿 token（顺带覆盖 TC-019）；登录慢时允许直接签名，但同一轮测试内必须至少有一条用例走真实登录。
- token 内 `role` 必须与账号表一致，避免"测试里 role 对、库里角色错"。

---

## 4. 对 B 的要求（接口设计侧）

| 要求 | 原因 |
| --- | --- |
| 会话依赖仍叫 `get_session`，时钟仍叫 `get_clock` | fixture 靠 `dependency_overrides` 注入，改名就全部失效 |
| 当前用户解析依赖单独暴露（如 `get_current_user`） | E 需要能覆盖成"指定角色 + 指定 id"来测越权 |
| 错误响应体固定 `{code, message, details?}` | 用例按 `code` 断言，不按中文文案断言 |
| 分页固定 `{items,total,page,size}` | 用例统一断言 `total` 与实际条数 |
| 所有接口挂在 `/api/v1` 下 | 用例路径固定 |

---

## 5. 禁止事项

1. ❌ 在 fixture 里 `DROP DATABASE` / `TRUNCATE` 整库（会破坏并行执行与他人环境）。
2. ❌ 用 `library_ms`（开发库）跑任何测试。
3. ❌ 用例依赖执行顺序（`test_a` 建的数被 `test_b` 用）。
4. ❌ 用中文文案做断言（文案会改）。
5. ❌ 在测试日志中打印密码、JWT 明文。

---

## 6. 验收清单（A 的 T09 完成标准，E 联合确认）

- [ ] `pytest -q` 全绿，且日志中可见 `SELECT DATABASE()` 断言通过。
- [ ] 故意把连接串指向 `library_ms` 时，测试**立即退出**且返回码 2（用一个临时环境变量验证一次，不提交）。
- [ ] 连续跑两次 `pytest`，结果完全一致（无残留数据）。
- [ ] TC-004/TC-008/TC-011/TC-012 改用 `librarian_headers` / `reader_headers` 后仍全绿。
- [ ] 生成列用例（A 的 `test_partial_unique_indexes.py`）在 MySQL 上通过。

---

## 7. 与用例表的对应关系

| fixture | 主要服务用例区段 |
| --- | --- |
| `client` + `admin/librarian/reader_headers` | TC-019～TC-086 全部接口用例 |
| `sql` / `raw_conn` | TC-076～TC-080（统计对账）、TC-087～TC-097（数据库对象）、TC-098～TC-101（并发） |
| `make_*` 工厂 | TC-028～TC-070（自建数据、不依赖种子） |
| `FixedClock` | TC-055、TC-068、TC-063（期限、罚款、保留期） |
