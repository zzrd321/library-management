"""统计 Controller（T20）。

依据：`docs/api/T10-接口契约-v1.md` §5.9；`docs/team/D-D1-接口适配层草案.md` §3（stats）。
```READER``` 访问任一接口返回 403（应用服务层判定）。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_operator, get_session
from src.api.schemas.stats import (
    CategoryStat,
    OverdueRow,
    StatsOverview,
    TopBook,
    TrendPoint,
)
from src.application.stats_service import StatsService
from src.domain.common.enums import Role
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/stats", tags=["统计"])


@router.get(
    "/overview",
    response_model=StatsOverview,
    summary="总览指标",
    description="仪表盘顶部统计卡：馆藏/读者/借阅/逾期/欠费/预约。",
)
def get_overview(
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> StatsOverview:
    service = StatsService(session, clock)
    return StatsOverview(**service.overview(operator[1]))


@router.get(
    "/trend",
    response_model=list[TrendPoint],
    summary="借还趋势",
    description="近 N 天每日借出/归还量（默认 30 天）。",
)
def get_trend(
    days: int = Query(30, ge=1, le=365, description="统计天数"),
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> list[TrendPoint]:
    service = StatsService(session, clock)
    return [TrendPoint(**row) for row in service.trend(operator[1], days)]


@router.get(
    "/top-books",
    response_model=list[TopBook],
    summary="热门图书 TOP N",
    description="按累计借阅次数降序（默认 10）。",
)
def get_top_books(
    limit: int = Query(10, ge=1, le=100, description="返回条数"),
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> list[TopBook]:
    service = StatsService(session, clock)
    return [TopBook(**row) for row in service.top_books(operator[1], limit)]


@router.get(
    "/categories",
    response_model=list[CategoryStat],
    summary="分类借阅占比",
    description="按借出物类型统计借阅次数，供分类饼图。",
)
def get_categories(
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> list[CategoryStat]:
    service = StatsService(session, clock)
    return [CategoryStat(**row) for row in service.categories(operator[1])]


@router.get(
    "/overdue",
    response_model=list[OverdueRow],
    summary="逾期清单",
    description="当前逾期未还记录（按应还日期升序，默认 10 条）。",
)
def get_overdue(
    limit: int = Query(10, ge=1, le=100, description="返回条数"),
    operator: tuple[int, Role] = Depends(get_operator),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> list[OverdueRow]:
    service = StatsService(session, clock)
    return [OverdueRow(**row) for row in service.overdue(operator[1], limit)]
