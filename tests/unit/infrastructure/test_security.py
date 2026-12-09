"""口令哈希与 JWT 单元测试（T11）。

依据：团队任务文档 T11；`docs/api/T10-接口契约-v1.md` §2。
不依赖数据库：只验证 bcrypt 与 JWT 本身的行为。
"""

from __future__ import annotations

import pytest

from src.domain.common.enums import Role
from src.infrastructure.security import (
    TokenInvalidError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_roundtrip():
    digest = hash_password("lib123")
    assert digest.startswith("$2b$")
    assert verify_password("lib123", digest) is True
    assert verify_password("lib124", digest) is False


def test_verify_rejects_empty_hash():
    assert verify_password("x", None) is False
    assert verify_password("x", "") is False
    assert verify_password("x", "not-a-bcrypt-hash") is False


def test_token_roundtrip_carries_identity():
    token = create_access_token(
        account_id=7, role=Role.LIBRARIAN, name="馆员甲", account="lib01"
    )
    claims = decode_access_token(token)
    assert claims.account_id == 7
    assert claims.role is Role.LIBRARIAN
    assert claims.name == "馆员甲"
    assert claims.account == "lib01"


def test_expired_token_rejected():
    token = create_access_token(
        account_id=1, role=Role.READER, name="王敏", account="2024001", expires_hours=-1
    )
    with pytest.raises(TokenInvalidError):
        decode_access_token(token)


def test_tampered_token_rejected():
    token = create_access_token(
        account_id=1, role=Role.READER, name="王敏", account="2024001"
    )
    with pytest.raises(TokenInvalidError):
        decode_access_token(token + "tampered")


def test_garbage_token_rejected():
    with pytest.raises(TokenInvalidError):
        decode_access_token("not.a.jwt")
