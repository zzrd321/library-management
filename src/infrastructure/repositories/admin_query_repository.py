"""管理员账号读写（T19）：馆员账号的列表 / 创建（含口令）/ 逻辑删除。

依据：`docs/api/T10-接口契约-v1.md` §5.8；`docs/team/D-D1-接口适配层草案.md` §2（AdminItem）。

说明：`/admins` 管理的是 ** librarians 表**的馆员账号（系统管理员账号由种子提供、不在接口内自增删）。
口令只以 bcrypt 哈希入库（T11 同一算法）。
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from src.infrastructure.orm_models.librarian import LibrarianORM


class AdminQueryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def search(
        self, *, keyword: Optional[str] = None, page: int = 1, size: int = 20
    ) -> tuple[list[dict], int]:
        query = self._session.query(LibrarianORM).filter(LibrarianORM.deleted == 0)
        if keyword:
            like = f"%{keyword}%"
            query = query.filter(
                or_(LibrarianORM.staff_no.like(like), LibrarianORM.name.like(like))
            )
        total = query.count()
        rows = (
            query.order_by(LibrarianORM.id.asc())
            .limit(size)
            .offset((page - 1) * size)
            .all()
        )
        return [self._row(orm) for orm in rows], total

    def get(self, admin_id: int) -> Optional[dict]:
        orm = (
            self._session.query(LibrarianORM)
            .filter(LibrarianORM.id == admin_id, LibrarianORM.deleted == 0)
            .first()
        )
        return self._row(orm) if orm else None

    def exists_staff_no(self, staff_no: str) -> bool:
        return (
            self._session.query(LibrarianORM.id)
            .filter(LibrarianORM.staff_no == staff_no, LibrarianORM.deleted == 0)
            .first()
            is not None
        )

    def create(
        self,
        *,
        staff_no: str,
        name: str,
        role: str,
        password_hash: str,
        created_at: datetime,
    ) -> dict:
        orm = LibrarianORM(
            staff_no=staff_no,
            name=name,
            role=role,
            password_hash=password_hash,
            created_at=created_at,
            deleted=0,
        )
        self._session.add(orm)
        self._session.flush()
        return self._row(orm)

    def deactivate(self, admin_id: int) -> Optional[dict]:
        orm = (
            self._session.query(LibrarianORM)
            .filter(LibrarianORM.id == admin_id, LibrarianORM.deleted == 0)
            .first()
        )
        if orm is None:
            return None
        orm.deleted = 1
        self._session.flush()
        return self._row(orm)

    @staticmethod
    def _row(orm: LibrarianORM) -> dict:
        return {
            "admin_id": orm.id,
            "staff_no": orm.staff_no,
            "name": orm.name,
            "role": orm.role,
            "created_at": orm.created_at.isoformat() if orm.created_at else None,
            "deleted": orm.deleted,
        }
