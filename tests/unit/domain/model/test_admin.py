"""Librarian / SystemAdmin 单测（BR-016、BR-014）。"""

from __future__ import annotations

from src.domain.common.enums import Role
from src.domain.model.staff import Librarian, SystemAdmin


def test_librarian_has_role() -> None:
    lib = Librarian(id=1, staff_no="L001", name="李四")
    assert lib.has_role(Role.LIBRARIAN) is True
    assert lib.has_role(Role.SYSTEM_ADMIN) is False
    assert lib.is_active() is True
    # 逻辑删除后仍不可作为有效操作人
    lib._deleted = True  # noqa: SLF001 测试直接置位以验证 is_active
    assert lib.is_active() is False


def test_system_admin_has_role() -> None:
    admin = SystemAdmin(id=1, staff_no="A001", name="王五")
    assert admin.has_role(Role.SYSTEM_ADMIN) is True
    assert admin.has_role(Role.LIBRARIAN) is False
    assert admin.is_active() is True


def test_admin_static_role() -> None:
    # 角色固定，不随构造参数漂移
    lib = Librarian(id=2, staff_no="L002", name="x", role=Role.LIBRARIAN)
    assert lib.role == Role.LIBRARIAN
    admin = SystemAdmin(id=2, staff_no="A002", name="y", role=Role.SYSTEM_ADMIN)
    assert admin.role == Role.SYSTEM_ADMIN
