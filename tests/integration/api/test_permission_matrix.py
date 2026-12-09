"""权限矩阵集成测试（TC-014 / NFR-003 / BR-016）。

依据：specs/15-test-plan.md TC-014（普通读者不能执行管理员操作）；
specs/07-architecture.md §4（用例—角色矩阵）；specs/14-api-spec.md §1.2（鉴权头）。

以参数化方式集中覆盖所有端点的越权路径：
- 普通读者（X-User-Id）调用仅限 LIBRARIAN / SYSTEM_ADMIN 的操作 → 403 PERMISSION_DENIED；
- LIBRARIAN 调用仅限 SYSTEM_ADMIN 的规则维护 → 403 PERMISSION_DENIED；
- 读者越权访问他人数据（查询他人借阅 / 冒用他人预约）→ 403 PERMISSION_DENIED；
- 缺失身份头 → 403 PERMISSION_DENIED；
- 多身份头冲突（X-User-Id + X-Librarian-Id）→ 400 AMBIGUOUS_IDENTITY。

说明：所有越权判定在应用服务层 require_role / 数据归属校验完成（NFR-003），
Controller 层依赖 get_operator / require_role 仅作快速失败；本测试统一断言
HTTP 状态码与统一错误体 code，无需前置构造业务数据（角色守卫先于业务加载）。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

BASE = "/api/v1"

# (method, path, headers, body, expected_status, expected_code)
PERMISSION_CASES = [
    # a. 普通读者借书 → 403
    ("POST", f"{BASE}/loans", {"X-User-Id": "1"},
     {"reader_id": 1, "barcode": "B1"}, 403, "PERMISSION_DENIED"),
    # b. 普通读者办证 → 403
    ("POST", f"{BASE}/cards", {"X-User-Id": "1"},
     {"reader_id": 1}, 403, "PERMISSION_DENIED"),
    # c. 馆员维护借阅规则（仅 SYSTEM_ADMIN）→ 403
    ("PUT", f"{BASE}/policies/borrow-rules", {"X-Librarian-Id": "1"},
     {"category": "UNDERGRADUATE", "max_books": 5, "loan_days": 30},
     403, "PERMISSION_DENIED"),
    # c. 馆员维护罚款规则（仅 SYSTEM_ADMIN）→ 403
    ("PUT", f"{BASE}/policies/fine-rules", {"X-Librarian-Id": "1"},
     {"item_type": "CHINESE_BOOK", "daily_rate": 0.25}, 403, "PERMISSION_DENIED"),
    # c'. 普通读者维护规则 → 403
    ("PUT", f"{BASE}/policies/borrow-rules", {"X-User-Id": "1"},
     {"category": "UNDERGRADUATE", "max_books": 5, "loan_days": 30},
     403, "PERMISSION_DENIED"),
    # d. 普通读者查询他人借阅 → 403
    ("GET", f"{BASE}/loans?reader_id=2", {"X-User-Id": "1"},
     None, 403, "PERMISSION_DENIED"),
    # 馆员添加管理员（仅 SYSTEM_ADMIN）→ 403
    ("POST", f"{BASE}/admins", {"X-Librarian-Id": "1"},
     {"staff_no": "LX", "name": "X"}, 403, "PERMISSION_DENIED"),
    # 普通读者查询罚款 → 403
    ("GET", f"{BASE}/fines?reader_id=1", {"X-User-Id": "1"},
     None, 403, "PERMISSION_DENIED"),
    # 普通读者手动结算罚款 → 403
    ("POST", f"{BASE}/fines/calculate", {"X-User-Id": "1"},
     {"loan_id": 1}, 403, "PERMISSION_DENIED"),
    # 普通读者创建标题 → 403
    ("POST", f"{BASE}/titles", {"X-User-Id": "1"},
     {"title": "T", "item_type": "CHINESE_BOOK"}, 403, "PERMISSION_DENIED"),
    # 普通读者添加副本 → 403
    ("POST", f"{BASE}/titles/1/items", {"X-User-Id": "1"},
     {"barcode": "B1", "location": "L", "item_type": "CHINESE_BOOK"},
     403, "PERMISSION_DENIED"),
    # 普通读者冒用他人预约 → 403（数据归属校验）
    ("POST", f"{BASE}/reservations", {"X-User-Id": "1"},
     {"title_id": 1, "reader_id": 2}, 403, "PERMISSION_DENIED"),
    # 缺失身份 / 凭据 → 401 UNAUTHORIZED（T11：未认证 401，越权 403）
    ("GET", f"{BASE}/loans", {}, None, 401, "UNAUTHORIZED"),
    # 多身份头冲突 → 400 AMBIGUOUS_IDENTITY
    ("POST", f"{BASE}/cards", {"X-User-Id": "1", "X-Librarian-Id": "1"},
     {"reader_id": 1}, 400, "AMBIGUOUS_IDENTITY"),
]


@pytest.mark.parametrize(
    "method,path,headers,body,expected_status,expected_code", PERMISSION_CASES
)
def test_permission_matrix(
    client: TestClient,
    method: str,
    path: str,
    headers: dict,
    body,
    expected_status: int,
    expected_code: str,
) -> None:
    fn = getattr(client, method.lower())
    kwargs: dict = {"headers": headers}
    if body is not None:
        kwargs["json"] = body
    resp = fn(path, **kwargs)
    assert resp.status_code == expected_status, resp.text
    assert resp.json()["code"] == expected_code
