"""OpenAPI 契约修正（T10）。

FastAPI 会为带请求体/参数的接口自动生成 `422 Validation Error` 响应文档，
但本项目契约（团队任务文档「错误码约定」+ specs/14-api-spec.md §1.3）要求
**请求校验失败返回 400 VALIDATION_FAILED**，统一错误体为 `{code,message,details}`。

本模块在生成 OpenAPI 时把 422 文档改写为 400 + `ErrorBody`，使 /docs、/openapi.json
与导出的 docs/api/openapi.json 和实际行为一致，避免 C/D 按 422 做拦截器。
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from src.api.schemas.errors import ErrorBody

_ERROR_SCHEMA_REF = {"$ref": "#/components/schemas/ErrorBody"}

_VALIDATION_400 = {
    "description": "请求校验失败（VALIDATION_FAILED）",
    "content": {"application/json": {"schema": _ERROR_SCHEMA_REF}},
}


def _rewrite_operations(spec: dict[str, Any]) -> None:
    schemas = spec.setdefault("components", {}).setdefault("schemas", {})
    schemas.setdefault("ErrorBody", ErrorBody.model_json_schema())

    for path_item in spec.get("paths", {}).values():
        for method, operation in path_item.items():
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            if not isinstance(operation, dict):
                continue
            responses = operation.setdefault("responses", {})
            if "422" in responses:
                responses.pop("422")
                responses.setdefault("400", dict(_VALIDATION_400))
            operation["responses"] = dict(sorted(responses.items()))


def install_contract_openapi(app: FastAPI) -> None:
    """用契约化 OpenAPI 生成器替换 FastAPI 默认实现（保留其缓存语义）。"""

    def _openapi() -> dict[str, Any]:
        if app.openapi_schema:
            return app.openapi_schema
        spec = get_openapi(
            title=app.title,
            version=app.version,
            openapi_version=app.openapi_version,
            description=app.description,
            routes=app.routes,
            tags=app.openapi_tags,
            servers=app.servers,
        )
        _rewrite_operations(spec)
        app.openapi_schema = spec
        return spec

    app.openapi = _openapi  # type: ignore[method-assign]
