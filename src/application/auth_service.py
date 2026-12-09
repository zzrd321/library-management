"""登录认证应用服务（T11）。

依据：团队任务文档 T11「/auth/login、/auth/me；bcrypt；JWT（HS256，8h）；角色守卫」；
specs/14-api-spec.md §1.2。

流程（login）：
1. 按固定顺序在 system_admins → librarians → readers 中找同名账号；
2. 逐个用 bcrypt 校验（同名多账号时取第一个口令匹配者）；
3. 未命中 / 口令为空 / 口令不符 → 统一 ``AuthenticationError``（401，不区分原因，防枚举）；
4. 签发 JWT，返回 ``{token, role, id, name}``。

``me``：用 token 中的 (role, id) 重新读库，避免 token 是旧快照（如账号被删/删除标志变化）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from src.application.errors import AuthenticationError
from src.domain.common.enums import Role
from src.infrastructure.repositories.identity_repository import (
    IdentityRecord,
    IdentityRepository,
)
from src.infrastructure.security import (
    TokenClaims,
    create_access_token,
    hash_password,
    verify_password,
)

# 账号不存在时也做一次 bcrypt 校验，避免用响应时间判断账号是否存在
_DUMMY_HASH = hash_password("dummy-password-for-timing")


@dataclass(frozen=True)
class LoginResult:
    token: str
    role: Role
    account_id: int
    name: str
    account: str


@dataclass(frozen=True)
class MeResult:
    account_id: int
    role: Role
    name: str
    account: str
    staff_no: Optional[str]
    reader_id: Optional[int]
    reader_no: Optional[str]
    reader_category: Optional[str]
    card_no: Optional[str]
    card_status: Optional[str]


class AuthService:
    def __init__(self, session) -> None:
        self._identity = IdentityRepository(session)

    def login(self, account: str, password: str) -> LoginResult:
        candidates = self._identity.find_accounts(account)
        if not candidates:
            verify_password(password, _DUMMY_HASH)
            raise AuthenticationError("账号或密码错误")

        matched = self._match(candidates, password)
        if matched is None:
            raise AuthenticationError("账号或密码错误")

        token = create_access_token(
            account_id=matched.account_id,
            role=matched.role,
            name=matched.name,
            account=matched.account,
        )
        return LoginResult(
            token=token,
            role=matched.role,
            account_id=matched.account_id,
            name=matched.name,
            account=matched.account,
        )

    def me(self, claims: TokenClaims) -> MeResult:
        record = self._identity.get_identity(claims.role, claims.account_id)
        if record is None:
            raise AuthenticationError("账号不存在或已停用")
        return self._to_me_result(record)

    # ------------------------------------------------------------------ 内部
    @staticmethod
    def _match(records: list[IdentityRecord], password: str) -> Optional[IdentityRecord]:
        for record in records:
            if verify_password(password, record.password_hash):
                return record
        return None

    @staticmethod
    def _to_me_result(record: IdentityRecord) -> MeResult:
        is_reader = record.role is Role.READER
        return MeResult(
            account_id=record.account_id,
            role=record.role,
            name=record.name,
            account=record.account,
            staff_no=None if is_reader else record.account,
            reader_id=record.account_id if is_reader else None,
            reader_no=record.account if is_reader else None,
            reader_category=record.reader_category,
            card_no=record.card_no,
            card_status=record.card_status,
        )
