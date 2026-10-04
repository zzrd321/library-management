"""LibrarianORM / SystemAdminORM ↔ Librarian / SystemAdmin 双向转换。

依据：specs/13-database-design.md §2.3 / §2.4；BR-016（角色静态判定）。
created_at 不在领域实体中，本 Mapper 不写该列（归 T-03b 注入 Clock，D-defaults-A）。
"""

from __future__ import annotations

from src.domain.common.enums import Role
from src.domain.model import Librarian, SystemAdmin
from src.infrastructure.orm_models.librarian import LibrarianORM
from src.infrastructure.orm_models.system_admin import SystemAdminORM


def to_domain_librarian(orm: LibrarianORM) -> Librarian:
    return Librarian(
        id=orm.id,
        staff_no=orm.staff_no,
        name=orm.name,
        role=Role(orm.role),
        deleted=bool(orm.deleted),
    )


def to_orm_librarian(staff: Librarian) -> LibrarianORM:
    return LibrarianORM(
        id=staff.id,
        staff_no=staff.staff_no,
        name=staff.name,
        role=staff.role.value,
        deleted=int(staff.deleted),
    )


def to_domain_system_admin(orm: SystemAdminORM) -> SystemAdmin:
    return SystemAdmin(
        id=orm.id,
        staff_no=orm.staff_no,
        name=orm.name,
        role=Role(orm.role),
        deleted=bool(orm.deleted),
    )


def to_orm_system_admin(staff: SystemAdmin) -> SystemAdminORM:
    return SystemAdminORM(
        id=staff.id,
        staff_no=staff.staff_no,
        name=staff.name,
        role=staff.role.value,
        deleted=int(staff.deleted),
    )
