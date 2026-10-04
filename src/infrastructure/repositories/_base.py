"""Repository 持久化辅助（基础设施层内部工具，不对外暴露）。

依据：specs/07-architecture.md §6（事务边界归应用服务层）；T-03b 计划「通用 save 策略」。
本模块仅封装「新增或更新」的通用逻辑：
- 不引入事务提交 / 回滚（C 约束，事务生命周期由 T-06+ 应用服务层管理）；
- 新增（orm.id is None）：session.add + flush；
- 更新（orm.id 已存在）：按主键取现存行，逐列拷贝标量字段后 flush；
- 拷贝时跳过 id / version / created_at：
  * version 属乐观锁 / 并发控制（D 约束），仅由 try_mark_borrowed 等显式语句变更，
    更新路径不得被置 NULL（否则丢失 0 与并发计数）；
  * created_at 属创建时间戳（A 约束），仅在新增时由 Clock 注入，更新时不覆盖
    （保留首次写入时刻；BookTitle / Loan 等领域实体本身无 created_at 字段，
     "时间戳注入发生在 ORM 层，不在领域层"）。
"""

from __future__ import annotations

from sqlalchemy.orm import Session

# 更新路径禁止被 persist 覆盖的列：主键、乐观锁版本、创建时间戳。
_SKIP_COLUMNS = ("id", "version", "created_at")


def persist(session: Session, orm, orm_cls):
    """新增或更新 orm，返回持久化后的 ORM 实例（已 flush）。"""
    if orm.id is None:
        session.add(orm)
        session.flush()
        return orm

    existing = session.get(orm_cls, orm.id)
    if existing is None:
        session.add(orm)
        session.flush()
        return orm

    for col in orm_cls.__table__.columns:
        name = col.name
        if name in _SKIP_COLUMNS:
            continue
        setattr(existing, name, getattr(orm, name))
    session.flush()
    return existing
