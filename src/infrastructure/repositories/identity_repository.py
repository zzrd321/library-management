"""账号身份读取（T11 登录与 /auth/me）。

三张账号表（``system_admins`` / ``librarians`` / ``readers``）在库层各自独立，
登录时按**固定顺序**解析同名 account（契约 T11「账号命名空间」）：

    system_admins.staff_no  →  librarians.staff_no  →  readers.reader_no

即同一串账号同时存在时，先命中者生效；种子账号 ``admin`` / ``lib01`` / ``2024001``
互不冲突，因此该规则对演示与测试无歧义。逻辑删除（``deleted=1``）的账号不可登录。

本类只做「读」，事务与业务判定在 ``AuthService``；不依赖 Web 框架。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from sqlalchemy.orm import Session

from src.domain.common.enums import Role
from src.infrastructure.orm_models.borrow_card import BorrowCardORM
from src.infrastructure.orm_models.librarian import LibrarianORM
from src.infrastructure.orm_models.reader import ReaderORM
from src.infrastructure.orm_models.system_admin import SystemAdminORM


@dataclass(frozen=True)
class IdentityRecord:
    """账号身份快照（登录校验与 /auth/me 共用）。"""

    account_id: int
    account: str
    name: str
    role: Role
    password_hash: Optional[str]
    reader_category: Optional[str] = None
    card_no: Optional[str] = None
    card_status: Optional[str] = None


class IdentityRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def find_accounts(self, account: str) -> list[IdentityRecord]:
        """按固定顺序返回全部同名账号（最多 3 条，通常 0~1 条）。"""
        return self._collect(
            SystemAdminORM.staff_no == account,
            LibrarianORM.staff_no == account,
            ReaderORM.reader_no == account,
        )

    def get_identity(self, role: Role, account_id: int) -> Optional[IdentityRecord]:
        """按「角色 + id」重新加载身份（token 是旧快照，/auth/me 以库为准）。"""
        for record in self._collect(
            SystemAdminORM.id == account_id,
            LibrarianORM.id == account_id,
            ReaderORM.id == account_id,
        ):
            if record.role == role:
                return record
        return None

    # ------------------------------------------------------------------ 内部
    def _collect(self, admin_filter, librarian_filter, reader_filter) -> list[IdentityRecord]:
        records: list[IdentityRecord] = []

        admin = (
            self._session.query(SystemAdminORM)
            .filter(admin_filter, SystemAdminORM.deleted == 0)
            .first()
        )
        if admin is not None:
            records.append(
                IdentityRecord(
                    account_id=admin.id,
                    account=admin.staff_no,
                    name=admin.name,
                    role=Role.SYSTEM_ADMIN,
                    password_hash=admin.password_hash,
                )
            )

        librarian = (
            self._session.query(LibrarianORM)
            .filter(librarian_filter, LibrarianORM.deleted == 0)
            .first()
        )
        if librarian is not None:
            records.append(
                IdentityRecord(
                    account_id=librarian.id,
                    account=librarian.staff_no,
                    name=librarian.name,
                    role=Role(librarian.role),
                    password_hash=librarian.password_hash,
                )
            )

        reader = (
            self._session.query(ReaderORM)
            .filter(reader_filter, ReaderORM.deleted == 0)
            .first()
        )
        if reader is not None:
            card = self._latest_card(reader.id)
            records.append(
                IdentityRecord(
                    account_id=reader.id,
                    account=reader.reader_no,
                    name=reader.name,
                    role=Role.READER,
                    password_hash=reader.password_hash,
                    reader_category=reader.reader_category,
                    card_no=card.card_no if card else None,
                    card_status=card.status if card else None,
                )
            )

        return records

    def _latest_card(self, reader_id: int) -> Optional[BorrowCardORM]:
        """读者最近一张借阅证（无证返回 None；注销证也返回，供前端提示状态）。"""
        return (
            self._session.query(BorrowCardORM)
            .filter(BorrowCardORM.reader_id == reader_id, BorrowCardORM.deleted == 0)
            .order_by(BorrowCardORM.issued_at.desc(), BorrowCardORM.id.desc())
            .first()
        )
