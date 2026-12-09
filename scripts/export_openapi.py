"""导出冻结的 OpenAPI 契约（T10）。

用法（在项目根目录执行）::

    python scripts/export_openapi.py

产物：``docs/api/openapi.json``（供 C/D/E 生成前端类型、写 mock 与接口测试）。
契约变更流程：修改后必须重新导出并通知 C/D/E（提前 1 天），见 docs/api/T10-接口契约-v1.md。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.main import app  # noqa: E402  （需先加入 sys.path）

OUTPUT = ROOT / "docs" / "api" / "openapi.json"


def main() -> int:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    spec = app.openapi()
    OUTPUT.write_text(
        json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"exported: {OUTPUT.relative_to(ROOT)}")
    print(f"paths: {len(spec.get('paths', {}))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
