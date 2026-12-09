"""口令哈希与 JWT 签发/校验（T11）。

依据：团队任务文档 T11（bcrypt + JWT HS256 8 小时）；specs/14-api-spec.md §1.2。

约定：
- 口令只以 bcrypt 哈希入库（``password_hash`` VARCHAR(255)）；
- 口令为 NULL 的账号**不可登录**（统一返回 401，不提示「未设置密码」，防账号枚举）；
- JWT 载荷只放 ``sub``（账号 id）、``role``、``name``、``account``、``iat``、``exp``，
  不放口令、联系方式等敏感字段；
- 密钥与有效期来自 ``src/config.py``（环境变量），不得硬编码。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from jwt import ExpiredSignatureError, InvalidTokenError

from src.config import JWT_ALGORITHM, JWT_EXPIRE_HOURS, JWT_SECRET
from src.domain.common.enums import Role

# bcrypt 计算强度（10 轮 ≈ 60~100ms，兼顾安全与登录响应）
_BCRYPT_ROUNDS = 10


class TokenInvalidError(Exception):
    """token 格式错误 / 签名不符 / 已过期（由 API 层映射为 401 UNAUTHORIZED）。"""


def hash_password(plain_password: str) -> str:
    """生成 bcrypt 哈希（种子数据与新增账号共用，避免两套算法）。"""
    digest = bcrypt.hashpw(
        plain_password.encode("utf-8"), bcrypt.gensalt(rounds=_BCRYPT_ROUNDS)
    )
    return digest.decode("ascii")


def verify_password(plain_password: str, password_hash: Optional[str]) -> bool:
    """校验口令；哈希为空或格式非法一律返回 False（不抛异常，避免泄露账号是否存在）。"""
    if not password_hash:
        return False
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), password_hash.encode("ascii")
        )
    except (ValueError, TypeError):
        return False


@dataclass(frozen=True)
class TokenClaims:
    """解析后的身份声明（API 层据此得到 ``(operator_id, operator_role)``）。"""

    account_id: int
    role: Role
    name: str
    account: str


def create_access_token(
    *,
    account_id: int,
    role: Role,
    name: str,
    account: str,
    expires_hours: Optional[int] = None,
    now: Optional[datetime] = None,
) -> str:
    """签发 JWT（默认 8 小时，``expires_hours`` 仅供测试构造过期 token）。"""
    issued_at = now or datetime.now(timezone.utc)
    hours = JWT_EXPIRE_HOURS if expires_hours is None else expires_hours
    payload = {
        "sub": str(account_id),
        "role": role.value,
        "name": name,
        "account": account,
        "iat": issued_at,
        "exp": issued_at + timedelta(hours=hours),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> TokenClaims:
    """校验签名与有效期并解析声明；失败抛 ``TokenInvalidError``。"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except ExpiredSignatureError as exc:
        raise TokenInvalidError("token expired") from exc
    except InvalidTokenError as exc:
        raise TokenInvalidError("invalid token") from exc

    try:
        return TokenClaims(
            account_id=int(payload["sub"]),
            role=Role(payload["role"]),
            name=str(payload.get("name", "")),
            account=str(payload.get("account", "")),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise TokenInvalidError("invalid token payload") from exc
