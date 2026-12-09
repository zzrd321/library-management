"""空库一键重建（T08）。

用法：
    # 用 root 重建开发库并灌种子
    set MYSQL_ROOT_PASSWORD=******  (PowerShell: $env:MYSQL_ROOT_PASSWORD="******")
    python scripts/init_db.py --db library_ms --seed

    # 只重建测试库结构（pytest 用），不给种子
    python scripts/init_db.py --db library_ms_test

    # 已用 root 手工建过库/账号时，跳过 00 脚本
    python scripts/init_db.py --db library_ms --seed --no-bootstrap

安全约束（依据 T08 与 docs/team §5）：
- 库名白名单：只允许 library_ms / library_ms_test（或以 library_ms 开头），
  防止误连本机其他课程库（dbem / sakila / world 等）；
- 执行前打印目标库名并要求确认（--yes 可跳过）；
- 01_schema.sql 含 DROP TABLE，**会清空目标库数据**。
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import pymysql
from sqlalchemy.engine import make_url

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = PROJECT_ROOT / "db" / "mysql"
ALLOWED_PREFIX = "library_ms"

# 允许以 `python scripts/init_db.py` 直接运行时导入 src 包
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# --------------------------------------------------------------------------
# SQL 语句切分（识别 -- / # 行注释、/* */ 块注释、引号内分号、DELIMITER 指令）
# --------------------------------------------------------------------------
def split_statements(script: str) -> list[str]:
    """把脚本切成可逐条执行的语句。

    支持 ``DELIMITER $$ ... END$$``：触发器/存储过程的 BEGIN...END 体内含分号，
    必须靠自定义分隔符切分；mysql 客户端与本脚本都按同一规则处理。
    """
    statements: list[str] = []
    buf: list[str] = []
    delimiter = ";"
    i, n = 0, len(script)
    quote: str | None = None

    def at_line_start(pos: int) -> bool:
        return pos == 0 or script[pos - 1] == "\n"

    while i < n:
        # DELIMITER 指令：只在语句缓冲区为空（即语句边界）时识别
        if at_line_start(i) and not "".join(buf).strip() and script[i : i + 9].upper() == "DELIMITER":
            end = script.find("\n", i)
            line = script[i : n if end == -1 else end]
            parts = line.split(None, 1)
            if len(parts) == 2 and parts[1].strip():
                delimiter = parts[1].strip()
            i = n if end == -1 else end + 1
            continue

        ch = script[i]
        if quote:
            buf.append(ch)
            if ch == "\\":                      # 转义字符，跳过下一个
                if i + 1 < n:
                    buf.append(script[i + 1])
                    i += 2
                    continue
            elif ch == quote:
                quote = None
            i += 1
            continue

        if ch in ("'", '"', "`"):
            quote = ch
            buf.append(ch)
            i += 1
            continue
        if script.startswith("--", i) or ch == "#":
            nl = script.find("\n", i)
            i = n if nl == -1 else nl
            continue
        if script.startswith("/*", i):
            end = script.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue
        if script.startswith(delimiter, i):
            stmt = "".join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
            i += len(delimiter)
            continue
        buf.append(ch)
        i += 1

    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


# --------------------------------------------------------------------------
# 连接与执行
# --------------------------------------------------------------------------
def _connect(url: str, database: str | None = None) -> pymysql.connections.Connection:
    u = make_url(url)
    return pymysql.connect(
        host=u.host or "127.0.0.1",
        port=u.port or 3306,
        user=u.username or "root",
        password=u.password or "",
        database=database,
        charset="utf8mb4",
        autocommit=True,
        connect_timeout=10,
    )


def _run_file(conn, path: Path, db: str | None) -> int:
    script = path.read_text(encoding="utf-8")
    statements = split_statements(script)
    if db:
        conn.select_db(db)
    with conn.cursor() as cur:
        for stmt in statements:
            cur.execute(stmt)
    return len(statements)


def _admin_url(explicit: str | None) -> tuple[str, str]:
    """返回 (admin_url, 来源说明)。"""
    if explicit:
        return explicit, "--admin-url"
    env_url = os.getenv("ADMIN_DATABASE_URL")
    if env_url:
        return env_url, "ADMIN_DATABASE_URL"
    root_pwd = os.getenv("MYSQL_ROOT_PASSWORD")
    if root_pwd:
        from urllib.parse import quote_plus

        # 主机/端口跟随 DB_HOST/DB_PORT，容器或远程 MySQL 也能初始化，
        # 不再写死 127.0.0.1:3306。
        from src.config import DB_HOST, DB_PORT

        return (
            f"mysql+pymysql://root:{quote_plus(root_pwd)}@{DB_HOST}:{DB_PORT}/",
            "MYSQL_ROOT_PASSWORD",
        )
    from src.config import DATABASE_URL

    return DATABASE_URL, "src.config.DATABASE_URL（应用账号，可能无建库权限）"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="按序执行 db/mysql/*.sql 重建数据库")
    parser.add_argument("--db", default="library_ms", help="目标库名（白名单前缀 library_ms）")
    parser.add_argument("--seed", action="store_true", help="执行 07_seed.sql 灌入种子数据")
    parser.add_argument("--no-bootstrap", action="store_true", help="跳过 00_create_db.sql（库与账号已存在）")
    parser.add_argument("--admin-url", default=None, help="建库用的管理员连接串（默认读环境变量）")
    parser.add_argument("--yes", action="store_true", help="跳过确认提示（CI/脚本调用）")
    args = parser.parse_args(argv)

    db = args.db.strip()
    if not db.startswith(ALLOWED_PREFIX) or any(c in db for c in "/\\ ;"):
        print(f"[拒绝] 库名 {db!r} 不在白名单（必须以前缀 {ALLOWED_PREFIX!r} 开头）", file=sys.stderr)
        return 2

    print(f"目标库：{db}")
    print("警告：01_schema.sql 含 DROP TABLE，会清空该库全部表与数据。")
    if not args.yes:
        answer = input("确认继续？输入库名以确认：").strip()
        if answer != db:
            print("[取消] 输入不匹配。")
            return 1

    admin_url, source = _admin_url(args.admin_url)
    print(f"管理员连接来源：{source}")

    if not args.no_bootstrap:
        try:
            conn = _connect(admin_url)
            try:
                n = _run_file(conn, SQL_DIR / "00_create_db.sql", None)
            finally:
                conn.close()
            print(f"[1/3] 00_create_db.sql 完成（{n} 条语句）")
        except pymysql.err.MySQLError as exc:
            print(f"[警告] 00_create_db.sql 失败：{exc}\n        若库与账号已存在，可加 --no-bootstrap 重试。", file=sys.stderr)
            if not args.no_bootstrap:
                return 3
    else:
        print("[1/3] 跳过 00_create_db.sql")

    conn = _connect(admin_url, database=db)
    try:
        n = _run_file(conn, SQL_DIR / "01_schema.sql", db)
        print(f"[2] 01_schema.sql 完成（{n} 条语句，13 张表）")

        if args.seed:
            n = _run_file(conn, SQL_DIR / "07_seed.sql", db)
            print(f"[3] 07_seed.sql 完成（{n} 条语句）")
        else:
            print("[3] 跳过 07_seed.sql（未指定 --seed）")

        # 视图 / 触发器 / 存储过程 / 函数 / 事件 / 权限：存在则按序执行
        # （放在种子之后，避免触发器拦截种子插入）
        for name in (
            "02_views.sql",
            "03_triggers.sql",
            "04_procedures.sql",
            "05_functions.sql",
            "06_events.sql",
            "08_privileges.sql",
        ):
            path = SQL_DIR / name
            if not path.exists():
                continue
            n = _run_file(conn, path, db)
            print(f"[4] {name} 完成（{n} 条语句）")

        with conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM information_schema.TABLES "
                "WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE'",
                (db,),
            )
            tables = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM readers")
            readers = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM loans")
            loans = cur.fetchone()[0]
        print(f"自检：表 {tables} 张，读者 {readers} 行，借阅 {loans} 行")
    finally:
        conn.close()

    print("完成。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
