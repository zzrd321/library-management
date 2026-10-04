"""图书管理员与系统管理员实体（BR-014、BR-016、G21）。

依据：specs/05-domain-model.md §3.18；specs/02-requirements.md BR-016（角色静态判定）、BR-014（逻辑删除）。
权限校验在应用服务层执行，本实体仅提供角色信息（G21）。
"""

from __future__ import annotations

from typing import Optional

from src.domain.common.enums import Role


class Librarian:
    def __init__(
        self,
        id: Optional[int],
        staff_no: str,
        name: str,
        role: Role = Role.LIBRARIAN,
        deleted: bool = False,
    ) -> None:
        self._id = id
        self._staff_no = staff_no
        self._name = name
        self._role = role
        self._deleted = deleted

    @property
    def id(self) -> Optional[int]:
        return self._id

    @property
    def staff_no(self) -> str:
        return self._staff_no

    @property
    def name(self) -> str:
        return self._name

    @property
    def role(self) -> Role:
        return self._role

    @property
    def deleted(self) -> bool:
        return self._deleted

    def is_active(self) -> bool:
        return not self._deleted

    def has_role(self, role: Role) -> bool:
        return self._role == role


class SystemAdmin:
    def __init__(
        self,
        id: Optional[int],
        staff_no: str,
        name: str,
        role: Role = Role.SYSTEM_ADMIN,
        deleted: bool = False,
    ) -> None:
        self._id = id
        self._staff_no = staff_no
        self._name = name
        self._role = role
        self._deleted = deleted

    @property
    def id(self) -> Optional[int]:
        return self._id

    @property
    def staff_no(self) -> str:
        return self._staff_no

    @property
    def name(self) -> str:
        return self._name

    @property
    def role(self) -> Role:
        return self._role

    @property
    def deleted(self) -> bool:
        return self._deleted

    def is_active(self) -> bool:
        return not self._deleted

    def has_role(self, role: Role) -> bool:
        return self._role == role
