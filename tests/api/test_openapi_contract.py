"""T10 OpenAPI 契约测试：422 文档已改写为 400 + ErrorBody，分页结构已进入契约。

依据：团队任务文档 T10；specs/14-api-spec.md §1.3。
"""

from __future__ import annotations

from src.main import app

_METHODS = {"get", "post", "put", "patch", "delete"}


def _spec() -> dict:
    app.openapi_schema = None  # 强制重新生成，避免其他用例缓存干扰
    return app.openapi()


def test_no_422_and_400_error_body_in_contract():
    spec = _spec()
    assert "ErrorBody" in spec["components"]["schemas"]
    for path, item in spec["paths"].items():
        for method, operation in item.items():
            if method not in _METHODS:
                continue
            responses = operation["responses"]
            assert "422" not in responses, f"{method.upper()} {path} 仍声明 422"

    # 有请求校验的接口必须以 400 声明，且引用统一错误体
    titles_get = spec["paths"]["/api/v1/titles"]["get"]["responses"]
    assert "400" in titles_get
    assert titles_get["400"]["content"]["application/json"]["schema"]["$ref"].endswith(
        "ErrorBody"
    )


def test_titles_response_uses_page_wrapper():
    spec = _spec()
    schema = spec["paths"]["/api/v1/titles"]["get"]["responses"]["200"]["content"][
        "application/json"
    ]["schema"]
    assert schema["$ref"].endswith("Page_TitleItem_")

    page = spec["components"]["schemas"]["Page_TitleItem_"]
    assert set(page["properties"]) == {"items", "total", "page", "size"}
