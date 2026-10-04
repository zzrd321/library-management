"""TC-018 保留期超时释放 —— 持久化层集成测试（BR-010）。

说明（重要，见 specs/19-ai-usage-log.md 第 47 次条目遗留项）：
src/ 中 ReservationQueue.release_expired 仅定义于领域层，当前**无任何**
应用服务 / 路由 / 定时任务调用入口（14-api-spec.md 未定义该端点）。
本测试验证「领域逻辑 + 持久化闭环」：
经真实 SQLite 落 READY(expired) + WAITING 两条预约 → 经 ReservationRepository
加载领域对象 → ReservationQueue.release_expired → Repository.save 持久化 →
断言：超时候选置 CANCELLED、队列下一位 WAITING 置 READY（保留期 +3 天）、
经 mapper 回读一致、且全程不产生任何罚款记录（BR-010 无惩罚）。

注：release_expired 仅处理预约状态机与 FIFO 晋升；"副本释放给下一位 / 置
AVAILABLE" 属缺失的触发入口（调用方）职责，不在本测试范围内，于遗留项登记。
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from src.domain.common.enums import ReservationStatus
from src.domain.model import BookTitle
from src.domain.service.reservation_queue import ReservationQueue
from src.infrastructure.clock import FixedClock
from src.infrastructure.orm_models.fine_record import FineRecordORM
from src.infrastructure.orm_models.reservation import ReservationORM
from src.infrastructure.repositories.reservation_repository import (
    ReservationRepositoryImpl,
)

NOW = datetime(2026, 10, 1, 12, 0, 0)
TITLE_ID = 10


def _title() -> BookTitle:
    return BookTitle(id=TITLE_ID, title="T", authors="A", isbn="978-1", items=[])


def _seed_reservations(session) -> None:
    session.add(
        ReservationORM(
            id=1,
            reader_id=1,
            title_id=TITLE_ID,
            created_at=(NOW - timedelta(days=5)).isoformat(),
            status="READY",
            ready_at=(NOW - timedelta(days=5)).isoformat(),
            expire_at=(NOW - timedelta(days=2)).isoformat(),  # 已超时
        )
    )
    session.add(
        ReservationORM(
            id=2,
            reader_id=2,
            title_id=TITLE_ID,
            created_at=(NOW - timedelta(days=4)).isoformat(),
            status="WAITING",
            ready_at=None,
            expire_at=None,
        )
    )
    session.commit()


def test_release_expired_cancels_and_promotes_next(session) -> None:
    _seed_reservations(session)
    repo = ReservationRepositoryImpl(session, FixedClock(NOW.date()))

    # 经 Repository 加载领域对象（模拟触发入口加载聚合）
    active = repo.find_active_by_title(TITLE_ID)
    assert len(active) == 2

    # 领域服务处理保留期超时释放（BR-010）
    cancelled = ReservationQueue.release_expired(_title(), active, NOW)
    assert len(cancelled) == 1
    assert cancelled[0].id == 1
    assert cancelled[0].status == ReservationStatus.CANCELLED

    # 持久化变更
    for r in active:
        repo.save(r)
    session.commit()

    # 回读：被取消者退出有效队列；下一位晋升 READY 且保留期 +3 天
    reloaded = {r.id: r for r in repo.find_active_by_title(TITLE_ID)}
    assert 1 not in reloaded  # CANCELLED 不在有效队列
    assert 2 in reloaded
    promoted = reloaded[2]
    assert promoted.status == ReservationStatus.READY
    assert promoted.expire_at == NOW + timedelta(days=3)

    # 经主键精确回读被取消记录
    cancelled_db = repo.get_by_id(1)
    assert cancelled_db is not None
    assert cancelled_db.status == ReservationStatus.CANCELLED

    # 全程不产生罚款记录（BR-010 超时释放无惩罚）
    assert session.query(FineRecordORM).count() == 0
