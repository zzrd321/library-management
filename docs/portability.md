# 换机移植指南

> 目标：把 `library-management-ai` 从开发机搬到另一台电脑，跑起「API + 前端单端口」，能登录、能借还。
> 适用版本：MySQL 版（14 张表），2026-12 收尾。

## 0. 支持范围

| 项 | 要求 | 说明 |
| --- | --- | --- |
| 操作系统 | Windows 10/11、Linux、macOS | 源码用 `pathlib`/相对路径，无 Windows 专有路径 |
| Python | 3.10+（实测 3.12.6） | 依赖见 `requirements.txt` / `requirements-dev.txt` |
| 数据库 | **仅 MySQL 8.0.x**（实测 8.0.35） | 用了生成列、`utf8mb4_0900_ai_ci`、EVENT；**不支持** SQLite / MariaDB / 5.7 / PostgreSQL |
| Node | ≥20.19（Vite 8 要求） | 只在「重新构建前端」时需要；`web/dist` 已构建时可不装 |
| 端口 | 8000（单端口）；5173 仅开发 | 可在命令里改 |
| 浏览器 | Chromium 内核 | 仅 E2E 需要，日常使用任意现代浏览器 |

## 1. 拷贝什么、不拷贝什么

**要拷贝**：`src/`、`db/`、`scripts/`、`tests/`、`specs/`、`docs/`、`web/src/`、`web/package.json`、`web/package-lock.json`、`web/dist/`、`web/vite.config.ts`、`web/index.html`、`requirements*.txt`、`pyproject.toml`、`.env.example`、`README.md`。

**绝对不要拷贝**：

| 目录/文件 | 原因 |
| --- | --- |
| `.venv/` | `pyvenv.cfg` 里写死了构建机的 Python 路径，换机必坏 |
| `web/node_modules/` | 含平台相关的二进制（esbuild/rolldown），换 OS/架构会坏；用 `npm ci` 重建 |
| `backup/` | 本机备份与旧库快照，交付物不需要 |
| `.edge-profile/`、`work/` | 本机浏览器配置与临时产物 |
| `library.db` | SQLite 时代的遗留文件，当前代码不读它 |
| `__pycache__/`、`.pytest_cache/` | 缓存 |

> 走 `git clone` 时，以上都已在 `.gitignore` 中；但 `web/dist` 也被忽略，克隆后需 `npm run build`（或从旧机单独拷 `dist/`）。

## 2. 目标机前置

1. 安装 Python 3.10+（Windows 勾选 “Add python.exe to PATH”）。
2. 安装 MySQL 8.0.x 服务端（记住 root 口令）。
3. 只有需要重新构建前端时，才装 Node ≥20.19。
4. 确认 8000 端口未被占用。

## 3. 操作步骤

### 3.1 放置代码

解压/克隆到任意目录，例如 Windows `D:\code\library-management-ai`，Linux `~/library-management-ai`。
路径尽量避免中文和空格（不是必须，但能少一类问题）。

### 3.2 建虚拟环境并装依赖

**Windows PowerShell**

```powershell
cd D:\code\library-management-ai
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -U pip
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

**Linux / macOS**

```bash
cd ~/library-management-ai
python3 -m venv .venv
.venv/bin/pip install -U pip
.venv/bin/pip install -r requirements-dev.txt
```

国内网络慢时加镜像：

```bash
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements-dev.txt
```

> `requirements-dev.txt` 比运行时多 `pytest`、`httpx`、`py`、`matplotlib`、`numpy`。
> 其中 `py` 是必需的：当前 pytest 9.1.1 在 `_pytest/compat.py` 里 `import py`，但它的元数据没声明该依赖。

### 3.3 准备 MySQL

启动服务：

```powershell
# Windows：服务名可能是 mysql80 / MySQL80，用 services.msc 确认
net start mysql80
```

```bash
# Linux
sudo systemctl start mysql
```

首次建库（需要 root）：

```powershell
mysql -u root -p < db/mysql/00_create_db.sql
```

该脚本会创建：

- 数据库 `library_ms`、`library_ms_test`；
- 账号 `lib_app` / `lib_clerk` / `lib_readonly`（口令在脚本里，**共享网络环境务必先改**）；
- 开发库 DML + EXECUTE、测试库 DDL 的授权。

**没有 root 时**的替代方案：由 DBA 建库建号后，设置 `DATABASE_URL`（或 `DB_*`）指向该库，并在初始化时加 `--no-bootstrap`：

```powershell
python scripts/init_db.py --db library_ms --seed --no-bootstrap
```

### 3.4 配置 `.env`

```powershell
copy .env.example .env
```

```bash
cp .env.example .env
```

按目标机修改 `DB_HOST` / `DB_PORT` / `DB_NAME` / `DB_USER` / `DB_PASSWORD`；`APP_ENV=dev` 可直接用默认值。

生产/共享环境额外做三件事：

1. `APP_ENV=prod`；
2. 设置强 `JWT_SECRET`（缺失会拒绝启动）：
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
3. 改掉 `00_create_db.sql` 与 `.env` 里的默认数据库口令，并保持两者一致。

`.env` 已加入 `.gitignore`，程序启动时由 `src/config.py` 自动加载；已存在的系统环境变量优先于文件。

### 3.5 初始化数据库（会清空目标库！）

```powershell
.\.venv\Scripts\python.exe scripts/init_db.py --db library_ms --seed --yes
```

Linux 用 `.venv/bin/python scripts/init_db.py --db library_ms --seed --yes`。

脚本按 `00 → 01 → 07 → 02…08` 顺序执行：建表、灌种子、视图/触发器/过程/函数/事件/权限。`01_schema.sql` 含 `DROP TABLE`，**只能对开发/演示库执行**。

验收：

```powershell
mysql -u lib_app -p library_ms -e "SELECT (SELECT COUNT(*) FROM readers) readers, (SELECT COUNT(*) FROM loans WHERE status='ACTIVE') active;"
```

应为 `50` 读者、`20` 在借。

### 3.6 前端

`web/dist/index.html` 已存在 → 可跳过本节。

需要重新构建时：

```powershell
cd web
npm ci
npm run build
cd ..
```

- Node 必须 ≥20.19（Vite 8）。
- 国内网络可先 `npm config set registry https://registry.npmmirror.com`。
- 本仓库统一用 **npm + `package-lock.json`**；不要混用 pnpm 锁文件。
- 构建产物目录可用环境变量 `WEB_DIST_DIR` 指向别处。

### 3.7 启动

```powershell
.\.venv\Scripts\python.exe -m uvicorn src.serve:app --host 0.0.0.0 --port 8000
```

```bash
.venv/bin/python -m uvicorn src.serve:app --host 0.0.0.0 --port 8000
```

- 必须用 `src.serve:app`：`src.main:app` 不含前端托管，访问 `/dashboard` 会得到 JSON 404。
- `--host 0.0.0.0` 供同一局域网其他设备访问；只本机用 `127.0.0.1`。
- 演示账号：`admin/admin123`、`lib01/lib123`、`2024001/123456`。
- 生产可加 `--workers 4`（Windows 下多进程需确认端口共享行为）。

### 3.8 验收清单

- `GET /health` → `{"status":"ok"}`
- `GET /` → 200 `text/html`（前端已挂载）
- `GET /docs` → 200 中文 Swagger
- `GET /api/v1/does-not-exist` → **404 JSON**（API 未被 SPA 吞掉）
- 三角色能登录；借还工作台能完成一次「借出 → 归还」
- 无数据库的机器：`pytest tests/unit -q`（117 条，约 1 秒）
- 有测试库的机器：`pytest -q`（453 条，约 4–6 分钟）

## 4. 数据迁移（可选）

**整库搬迁**：

```bash
# 旧机
mysqldump -u root -p --single-transaction --routines --triggers --events library_ms > library_ms.sql

# 新机：先执行 00_create_db.sql 建库建号，再导入
mysql -u root -p library_ms < library_ms.sql
```

导入后不要再跑 `init_db.py --seed`（会清空并重置数据）。事件/过程/触发器需要 root 或相应权限。

**只迁业务数据**：用系统自带的 CSV 导入/导出（`/admin/import/*`、`/export/*`），适合换库或补数据。

**注意**：

- `JWT_SECRET` 不变则旧 token 继续有效；换掉后所有用户需重新登录。
- 不要把旧机的 `library.db` 当成数据源，它不参与当前系统。

## 5. 常见问题

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `Can't connect to MySQL server (2003)` | MySQL 未启动/端口不对 | 启动服务，检查 `DB_HOST`/`DB_PORT`；容器/远程库确认防火墙 |
| `Access denied for user 'lib_app' (1045)` | 账号未建或口令不一致 | 用 root 重跑 `00_create_db.sql`，同步 `.env` |
| `cryptography` 相关报错 | MySQL 8 默认 `caching_sha2_password` | `pip install cryptography`（已在 requirements 中） |
| `Table 'library_ms.readers' doesn't exist` | 只建库没建表 | 跑 `scripts/init_db.py` |
| 页面全是 JSON `{"code":"NOT_FOUND"}` | 用了 `src.main:app` | 改用 `src.serve:app`，并确认 `web/dist/index.html` 存在 |
| 端口被占用 | 8000 已有进程 | 换端口或结束旧进程（`netstat -ano | findstr :8000`） |
| 中文乱码 | 连接串缺 `charset=utf8mb4` | 用 `src.config.build_url` 拼连接串；库/表统一 `utf8mb4` |
| `pytest` 报「必须连接 library_ms_test*」 | 测试库名指错 | 改回 `library_ms_test` 或 `library_ms_test_xx` |
| `npm ci` 失败 | Node <20.19 或 registry 不通 | 升级 Node；设置 npmmirror registry |
| `pnpm install` 报 `ERR_PNPM_STORE_DIR_OPEN_OPERATION_LOCK` | 受限沙箱的 store 锁 | 改用 `npm ci` |
| `pip install` 报临时目录 `Permission denied` | 受限沙箱禁止 pip 回读临时文件 | 在普通终端执行，或给 pip 指定可写的 `TMP`/`TEMP` |

## 6. Linux 差异

- MySQL：`sudo systemctl start mysql`，首次用 `sudo mysql_secure_installation`；root 认证方式可能是 `auth_socket`，改用 `sudo mysql` 执行 00 脚本。
- Python：解释器是 `.venv/bin/python`，不是 `.venv\Scripts\python.exe`。
- 中文字体：ER 图脚本需要 CJK 字体（`fonts-noto-cjk` / `wqy-zenhei`），否则图上中文变方块。
- E2E：用 `chromium`/`google-chrome` 开 `--remote-debugging-port=9333`，脚本本身只连 `E2E_CDP`。
- 长期运行建议交给 systemd/supervisor，或后续补 Docker（当前仓库未含 Dockerfile）。

## 7. 回滚

- 代码：`git log --oneline` 找到上个提交后 `git revert <sha>` 或 `git reset --hard <sha>`。
- 数据库：导入第 4 节导出的 `library_ms.sql`。
- 本机改动前备份在 `backup/portability-20261209-2005/`（含旧 `.venv` 与原始配置）。
