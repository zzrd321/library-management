# Library Management AI

基于 FastAPI / SQLAlchemy / SQLite 的图书馆管理系统（教学实验项目）。

## 技术栈

- Python 3.10+
- FastAPI
- SQLAlchemy 2.0
- SQLite（WAL 模式）
- Pydantic
- pytest + httpx（测试）

## 目录结构（分层骨架）

```
src/
  api/            表现层（路由、DTO、依赖、异常处理器）
  application/    应用服务层（用例编排、事务边界、权限校验）
  domain/         领域层（实体、值对象、策略、领域服务、Repository 接口）
  infrastructure/ 基础设施层（ORM、仓储实现、DB、时钟、种子数据）
tests/
  unit/ integration/ api/  三层测试
```

## 启动（开发）

```bash
pip install -e .
uvicorn src.main:app --reload
```

健康检查：`GET /health` → `{"status": "ok"}`

## 测试

```bash
pytest
```

## 说明

- 数据库初始化由 `seed` 脚本或测试 fixture 显式触发，不在 `src/main.py` 自动建库。
- 实现阶段禁止修改 baseline 规格（`specs/**` 与 `constitution.md`）。
