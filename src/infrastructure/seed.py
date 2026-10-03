"""种子数据（基础设施层，占位）。

本文件在 T-01 仅做建表；完整种子数据由后续任务逐步追加。
  - 读者 / 标题 / 副本 / 管理员：T-06 / T-07
  - 借阅规则（BorrowPolicy，按读者类型 5 条）：T-04
  - 罚款规则（FineRule，按借出物类型 5 条）：T-05

依据：specs/07-architecture.md §2.4；specs/16-tasks.md（T-04/T-05 负责写入默认规则）。
"""

from __future__ import annotations

from sqlalchemy import Engine

from src.infrastructure.db import Base, init_db

# 后续任务在此导入 ORM 模型以注册表结构：
# from src.infrastructure import orm_models


def seed_database(engine: Engine) -> None:
    """初始化数据库（建表）。

    T-01 阶段仅创建全部表；业务种子数据按上方注释的任务归属逐步追加。
    """
    # 确保 ORM 模型已注册到 Base.metadata（当前无模型，留待 T-03）
    init_db(engine)
