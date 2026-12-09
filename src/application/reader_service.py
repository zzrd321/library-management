"""读者应用服务（UC-001 注册 + T13 列表/详情/编辑/删除/按证号查询）。

依据：`docs/api/T10-接口契约-v1.md` §5.1；`docs/team/D-D1-接口适配层草案.md` §2；
specs/14-api-spec.md §2.1。

职责：
- 注册：reader_no 唯一性 → Factory 构造 → 持久化；
- 查询：角色校验后走读模型（``ReaderQueryRepository``，批量聚合，避免 N+1）；
- 编辑：reader_no 不可改；只改 name/contact/grade/department，且**不触碰 password_hash**；
- 删除：逻辑删除；有在借或未缴罚款时 409（``INFLIGHT_BUSINESS``）。

事务边界：写操作在应用服务层显式 commit / rollback。
"""

from __future__ import annotations

from typing import Optional

from src.application.errors import PermissionDeniedError
from src.domain.common.enums import ReaderCategory, Role
from src.domain.common.errors import (
    DuplicateKeyError,
    EntityNotFoundError,
    InflightBusinessExists,
    ValidationError,
)
from src.domain.common.reader_number import ReaderNumber
from src.domain.factory import ReaderFactory
from src.domain.model import Reader, StudentReader, TeacherReader
from src.domain.repository.reader_repository import ReaderRepository
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.fine_record_repository import FineRecordRepositoryImpl
from src.infrastructure.repositories.loan_repository import LoanRepositoryImpl
from src.infrastructure.repositories.reader_query_repository import ReaderQueryRepository
from src.infrastructure.repositories.reader_repository import ReaderRepositoryImpl

_READER_MANAGERS = (Role.LIBRARIAN, Role.SYSTEM_ADMIN)


def _require_role(operator_role: Role, *allowed: Role) -> None:
    if operator_role not in allowed:
        raise PermissionDeniedError(
            f"role {operator_role.value} is not allowed for this operation"
        )


class ReaderService:
    def __init__(self, session, clock: Clock) -> None:
        self._session = session
        self._clock = clock
        self._reader_repo: ReaderRepository = ReaderRepositoryImpl(session, clock)
        self._query = ReaderQueryRepository(session)
        self._loan_repo = LoanRepositoryImpl(session, clock)
        self._fine_repo = FineRecordRepositoryImpl(session, clock)

    # ------------------------------------------------------------------ 注册
    def register(
        self,
        reader_no: str,
        name: str,
        reader_category: str,
        contact: str | None = None,
        grade: str | None = None,
        department: str | None = None,
    ) -> Reader:
        # 1. 业务唯一键校验（Pydantic 已做语法校验，这里是业务层唯一性校验）
        if self._reader_repo.exists_by_reader_no(reader_no):
            raise DuplicateKeyError("reader number already exists")

        # 2. 枚举校验：非法 reader_category → 400 VALIDATION_FAILED
        try:
            category = ReaderCategory(reader_category)
        except ValueError:
            raise ValidationError("reader_category is not a valid enum value")

        # 3. 经工厂构造（registered_at 由 Clock 注入，工厂不感知系统时间）
        extra: dict = {}
        if category is ReaderCategory.TEACHER:
            extra["department"] = department
        else:
            extra["grade"] = grade
        reader = ReaderFactory.create(
            category=category,
            name=name,
            reader_number=ReaderNumber(reader_no),
            contact=contact,
            registered_at=self._clock.today(),
            **extra,
        )

        # 4. 单事务持久化（_base.persist 仅 flush；此处显式 commit）
        try:
            saved = self._reader_repo.save(reader)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        return saved

    # ------------------------------------------------------------------ 查询
    def search(
        self,
        operator_role: Role,
        *,
        keyword: Optional[str] = None,
        category: Optional[str] = None,
        card_status: Optional[str] = None,
        has_overdue: bool = False,
        include_deleted: bool = False,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[dict], int]:
        _require_role(operator_role, *_READER_MANAGERS)
        return self._query.search(
            keyword=keyword,
            category=self._category_value(category),
            card_status=self._card_status_filter(card_status),
            has_overdue=has_overdue,
            include_deleted=include_deleted,
            page=page,
            size=size,
            today=self._clock.today(),
        )

    def get_detail(self, operator_role: Role, reader_id: int) -> dict:
        _require_role(operator_role, *_READER_MANAGERS)
        return self._detail(reader_id)

    def snapshot(self, reader_id: int) -> dict:
        """无角色校验的读模型快照（注册成功后回填响应，调用方已完成写权限判定）。"""
        return self._detail(reader_id)

    def find_by_card(self, operator_role: Role, card_no: str) -> dict:
        """工作台：按借阅证号一次性取读者 + 额度 + 在借 + 逾期 + 欠费 + 预约。"""
        _require_role(operator_role, *_READER_MANAGERS)
        workbench = self._query.find_by_card_no(card_no, today=self._clock.today())
        if workbench is None:
            raise EntityNotFoundError("card not found")
        return workbench

    # ------------------------------------------------------------------ 编辑
    def update(self, operator_role: Role, reader_id: int, changes: dict) -> dict:
        """编辑读者资料；``changes`` 只允许 name/contact/grade/department（reader_no 不可改）。"""
        _require_role(operator_role, *_READER_MANAGERS)
        reader = self._reader_repo.get_by_id(reader_id)
        if reader is None:
            raise EntityNotFoundError("reader not found")

        reader.update_profile(
            name=changes.get("name") if "name" in changes else None,
            contact=changes.get("contact") if "contact" in changes else None,
        )
        if isinstance(reader, StudentReader) and "grade" in changes:
            reader.update_grade(changes["grade"])
        if isinstance(reader, TeacherReader) and "department" in changes:
            reader.update_department(changes["department"])

        try:
            self._reader_repo.save(reader)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        return self.get_detail(operator_role, reader_id)

    # ------------------------------------------------------------------ 删除
    def deactivate(self, operator_role: Role, reader_id: int) -> None:
        """逻辑删除；有在借或未缴罚款 → 409 INFLIGHT_BUSINESS。"""
        _require_role(operator_role, Role.SYSTEM_ADMIN)
        reader = self._reader_repo.get_by_id(reader_id)
        if reader is None:
            raise EntityNotFoundError("reader not found")

        if self._loan_repo.find_active_by_reader(reader_id):
            raise InflightBusinessExists("reader has active loans")
        if self._fine_repo.find_unpaid_by_reader(reader_id):
            raise InflightBusinessExists("reader has unpaid fines")

        reader.deactivate()
        try:
            self._reader_repo.save(reader)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise

    # ------------------------------------------------------------------ 内部
    def _detail(self, reader_id: int) -> dict:
        detail = self._query.get_detail(reader_id, today=self._clock.today())
        if detail is None:
            raise EntityNotFoundError("reader not found")
        return detail

    @staticmethod
    def _category_value(category: Optional[str]) -> Optional[str]:
        if not category:
            return None
        try:
            return ReaderCategory(category).value
        except ValueError:
            raise ValidationError("reader_category is not a valid enum value")

    @staticmethod
    def _card_status_filter(card_status: Optional[str]) -> Optional[str]:
        if not card_status:
            return None
        value = card_status.upper()
        if value == "NONE":
            return value
        allowed = {"ACTIVE", "LOST", "FROZEN", "CANCELLED"}
        if value not in allowed:
            raise ValidationError("card_status is not a valid enum value")
        return value
