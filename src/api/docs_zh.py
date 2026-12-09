"""中文接口文档页（本地化 Swagger UI）。

项目没有独立前端，测试入口就是 FastAPI 的 Swagger 文档页。本模块负责：

1. 用本地 ``swagger-ui-bundle``（不依赖外网 CDN）渲染 ``/docs``；
2. 引入 ``static/swagger-zh.js``，把 Swagger UI 的界面文案（Try it out / Execute /
   Parameters / Responses …）翻译成中文；
3. 顶部给出身份头与金额单位的测试提示。

接口本身的标题、标签、说明在 ``src/main.py`` 与各 router 中维护。
"""

from __future__ import annotations

from pathlib import Path

from fastapi.responses import HTMLResponse

STATIC_DIR = Path(__file__).resolve().parent / "static"

_DOCS_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>__TITLE__ - 接口文档</title>
  <link rel="icon" type="image/png" href="/static/favicon-32x32.png">
  <link rel="stylesheet" href="/static/swagger-ui.css">
  <style>
    body { margin: 0; background: #fafafa; }
    .zh-hint {
      box-sizing: border-box;
      padding: 10px 18px;
      font: 13px/1.7 -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif;
      color: #1f3a5f;
      background: #eaf2ff;
      border-bottom: 1px solid #cfe0ff;
    }
    .zh-hint strong { color: #0b4ea2; }
    .zh-hint code {
      padding: 1px 5px;
      border-radius: 3px;
      background: #d7e7ff;
      font-family: Consolas, monospace;
    }
    /* Swagger 用 CSS 伪元素生成 "required"，改为中文 */
    .swagger-ui .parameter__name.required:after {
      content: "必填";
      font-size: 10px;
      color: rgba(200, 60, 0, 0.85);
    }
  </style>
</head>
<body>
  <div class="zh-hint">
    <strong>测试提示：</strong>
    读者身份用 <code>X-User-Id</code>，馆员用 <code>X-Librarian-Id</code>，
    系统管理员用 <code>X-Admin-Id</code>；每个请求至多携带一个身份头。
    金额单位均为「元」。点开任一接口后点「试一试」即可直接发送请求。
  </div>
  <div id="swagger-ui"></div>
  <script src="/static/swagger-ui-bundle.js"></script>
  <script>
    window.ui = SwaggerUIBundle({
      url: "__OPENAPI_URL__",
      dom_id: "#swagger-ui",
      deepLinking: true,
      presets: [SwaggerUIBundle.presets.apis],
      layout: "BaseLayout",
      filter: true,
      displayRequestDuration: true,
      tryItOutEnabled: true,
      docExpansion: "__DOC_EXPANSION__",
      defaultModelsExpandDepth: -1,
      persistAuthorization: true
    });
  </script>
  <script src="/ui-assets/swagger-zh.js"></script>
</body>
</html>
"""


def render_docs_html(
    title: str, openapi_url: str, doc_expansion: str = "list"
) -> HTMLResponse:
    """渲染中文 Swagger 文档页。

    ``doc_expansion``：``list``（默认，只展开标签）/ ``full``（展开全部接口，便于 Ctrl+F）。
    """
    if doc_expansion not in ("list", "full", "none"):
        doc_expansion = "list"
    html = (
        _DOCS_HTML.replace("__TITLE__", title)
        .replace("__OPENAPI_URL__", openapi_url)
        .replace("__DOC_EXPANSION__", doc_expansion)
    )
    return HTMLResponse(html)
