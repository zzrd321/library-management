"""读者注册应用服务（UC-001）。

依据：specs/09-design-model.md §2.2 / §3.5（UC-002 相关）；specs/14-api-spec.md §2.1。
职责顺序：必填/枚举校验 → reader_no 唯一性 → ReaderFactory 构造 → 持久化 → 返回实体。
事务边界：一个方法 = 一个事务（with session.begin()）。
不在 Controller 中做业务判断（constitution 第 5 条）。
"""

from __future__ import annotations

from src.domain.common.enums import ReaderCategory
from src.domain.common.errors import ValidationError
from src.domain.common.reader_number import ReaderNumber
from src.domain.factory import ReaderFactory
from src.domain.model import Reader
from src.domain.repository.reader_repository import ReaderRepository
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.reader_repository import ReaderRepositoryImpl


class ReaderService:
    def __init__(self, session, clock: Clock) -> None:
        self._session = session
        self._clock = clock
        self._reader_repo: ReaderRepository = ReaderRepositoryImpl(session, clock)

    def register(
        self,
        reader_no: str,
        name: str,
        reader_category: str,
        contact: str | None = None,
    ) -> Reader:
        # 1. 业务唯一键校验（Pydantic 已做语法校验，这里是业务层唯一性校验）
        if self._reader_repo.exists_by_reader_no(reader_no):
            raise ValidationError(
                "reader number already exists",
                details={"reason": "DUPLICATE_KEY"},
            )

        # 2. 枚举校验：非法 reader_category → 400 VALIDATION_FAILED
        try:
            category = ReaderCategory(reader_category)
        except ValueError:
            raise ValidationError("reader_category is not a valid enum value")

        # 3. 经工厂构造（registered_at 由 Clock 注入，工厂不感知系统时间）
        reader = ReaderFactory.create(
            category=category,
            name=name,
            reader_number=ReaderNumber(reader_no),
            contact=contact,
            registered_at=self._clock.today(),
        )

        # 4. 单事务持久化（_base.persist 仅 flush；此处显式 commit，
        #    不使用 with session.begin()：persist 的 flush 已触发 Session 自动开启事务，
        #    再套 begin() 会抛 InvalidRequestError "A transaction is already begun"）。
        try:
            saved = self._reader_repo.save(reader)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        return saved
