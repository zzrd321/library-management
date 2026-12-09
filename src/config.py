"""运行配置（环境变量驱动，T06）。

依据：docs/team 第二部分 T06；技术基线「MySQL 8.0.35 + PyMySQL」。
约定：
- 所有可通过环境变量覆盖，默认值仅用于本机开发/演示；
- 口令不写死在代码里，优先读 ``DATABASE_URL``；未提供时按分项变量拼接；
- ``.env`` 在模块导入时由内置极简加载器读取（无额外依赖），仓库内只提交 ``.env.example``；
- ``APP_ENV=prod`` 时缺少 ``JWT_SECRET`` 直接拒绝启动，避免把开发密钥带上线。
"""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import quote_plus

#: 项目根目录（library-management-ai/），用于定位 .env 与 web/dist
PROJECT_ROOT: Path = Path(__file__).resolve().parents[1]


def _load_dotenv(path: Path) -> None:
    """极简 ``.env`` 加载器（KEY=VALUE / # 注释），不引入额外依赖。

    - 已存在的进程环境变量优先（``setdefault``），命令行/容器注入可覆盖文件；
    - 文件不存在、编码异常时静默跳过，保持“没有 .env 也能跑”；
    - 只支持最基本的 ``KEY=VALUE``，值不要写行内注释（写在上一行）。
    """
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return
    for raw in content.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if not key:
            continue
        os.environ.setdefault(key, value.strip().strip('"').strip("'"))


_load_dotenv(PROJECT_ROOT / ".env")

#: dev / prod；prod 会收紧默认值（见文件末尾认证段）
APP_ENV: str = os.getenv("APP_ENV", "dev")

DB_HOST: str = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT: str = os.getenv("DB_PORT", "3306")
DB_NAME: str = os.getenv("DB_NAME", "library_ms")
DB_USER: str = os.getenv("DB_USER", "lib_app")
DB_PASSWORD: str = os.getenv("DB_PASSWORD", "LibApp2024Dev")
TEST_DB_NAME: str = os.getenv("TEST_DB_NAME", "library_ms_test")

# 连接池：MySQL 长连接需 pre_ping 探活，避免 wait_timeout 断链（T06 要求）
DB_POOL_SIZE: int = int(os.getenv("DB_POOL_SIZE", "5"))
DB_MAX_OVERFLOW: int = int(os.getenv("DB_MAX_OVERFLOW", "10"))
DB_POOL_RECYCLE: int = int(os.getenv("DB_POOL_RECYCLE", "1800"))


def build_url(db_name: str = DB_NAME) -> str:
    """按分项配置拼 MySQL URL（utf8mb4 显式声明，避免中文乱码）。"""
    return (
        f"mysql+pymysql://{quote_plus(DB_USER)}:{quote_plus(DB_PASSWORD)}"
        f"@{DB_HOST}:{DB_PORT}/{db_name}?charset=utf8mb4"
    )


DATABASE_URL: str = os.getenv("DATABASE_URL") or build_url()
TEST_DATABASE_URL: str = os.getenv("TEST_DATABASE_URL") or build_url(TEST_DB_NAME)

# ---------------------------------------------------------------------------
# 认证（T11）：bcrypt 口令哈希 + JWT（HS256，8 小时）
# - JWT_SECRET 必须由部署方通过环境变量提供；默认值仅用于本机开发与测试。
# - AUTH_ALLOW_LEGACY_HEADERS：仅测试环境保留 X-User-Id / X-Librarian-Id /
#   X-Admin-Id 兼容通道；生产应设为 0（团队任务文档「生产禁用」）。
# ---------------------------------------------------------------------------
_jwt_secret = os.getenv("JWT_SECRET")
if not _jwt_secret:
    if APP_ENV == "prod":
        raise RuntimeError("APP_ENV=prod 时必须通过环境变量或 .env 提供 JWT_SECRET")
    _jwt_secret = "dev-only-insecure-secret-change-in-production-0123456789"
JWT_SECRET: str = _jwt_secret
JWT_ALGORITHM: str = "HS256"
JWT_EXPIRE_HOURS: int = int(os.getenv("JWT_EXPIRE_HOURS", "8"))

# 兼容头默认只在 dev/test 开启；prod 必须显式配置才能打开
AUTH_ALLOW_LEGACY_HEADERS: bool = (
    os.getenv(
        "AUTH_ALLOW_LEGACY_HEADERS", "0" if APP_ENV == "prod" else "1"
    )
    == "1"
)
