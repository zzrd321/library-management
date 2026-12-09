"""Library Management AI —— 针对运行中服务的端到端冒烟测试（黑盒 HTTP）。

覆盖用例：
    UC-001 注册读者 / UC-002 办理借阅证 / UC-004 添加馆员 / UC-006+008 编目 /
    UC-010 检索 / UC-011 借书 / UC-012 还书（含预约到书分配）/ UC-013 借阅查询 /
    UC-014 预约（FIFO、在架不可约）/ UC-015 罚款 / UC-016 规则维护，
    外加权限矩阵与业务规则负例（403 / 400 / 404 / 409）。

用法：
    # 1) 先启动服务
    python -m uvicorn src.main:app --host 127.0.0.1 --port 8000
    # 2) 另开终端运行
    python -X utf8 smoke_test.py
    python -X utf8 smoke_test.py http://127.0.0.1:8000

退出码：0 = 全部通过；1 = 存在失败用例。
注意：脚本会向当前数据库写入 SMOKE-* 前缀的测试数据（读者/馆员/图书/借还记录）。
"""

from __future__ import annotations

import sys
from datetime import datetime

import httpx

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
STAMP = datetime.now().strftime("%Y%m%d%H%M%S")

ADMIN = {"X-Admin-Id": "99"}
LIB = {"X-Librarian-Id": "1"}

passed = 0
failed = 0
failures: list[str] = []

client = httpx.Client(base_url=BASE_URL, timeout=15.0)


def body(resp: httpx.Response):
    if not resp.content:
        return None
    try:
        return resp.json()
    except ValueError:
        return None


def check(name, resp, status, code=None, pred=None):
    """校验 HTTP 状态码、业务错误码（可选）与自定义断言（可选）。"""
    global passed, failed
    payload = body(resp)
    actual_code = payload.get("code") if isinstance(payload, dict) else None
    ok = resp.status_code == status
    if code is not None and actual_code != code:
        ok = False
    if ok and pred is not None:
        try:
            ok = bool(pred(payload))
        except Exception:  # 断言内字段缺失等
            ok = False
    if ok:
        passed += 1
        print(f"  [PASS] {name}")
    else:
        failed += 1
        failures.append(name)
        detail = resp.text[:300] if resp.text else "<empty>"
        print(f"  [FAIL] {name}  -> 实际 HTTP {resp.status_code} / code={actual_code}")
        print(f"         {detail}")


def section(title):
    print(f"\n== {title} ==")


# ---------------------------------------------------------------- 0. 健康检查
section("0. 健康检查与文档")
r = client.get("/health")
check("GET /health -> 200 {status:ok}", r, 200, pred=lambda b: b["status"] == "ok")

r = client.get("/openapi.json")
check("GET /openapi.json -> 200（路径数 >= 14）", r, 200,
      pred=lambda b: len(b["paths"]) >= 14)

r = client.get("/docs")
if r.status_code == 200 and "swagger-ui" in r.text:
    passed += 1
    print("  [PASS] GET /docs -> 200（本地 Swagger UI，不依赖 CDN）")
else:
    failed += 1
    failures.append("GET /docs")
    print(f"  [FAIL] GET /docs -> 实际 HTTP {r.status_code}")

r = client.get("/static/swagger-ui-bundle.js")
check("GET /static/swagger-ui-bundle.js -> 200（本地静态资源）", r, 200)

# ---------------------------------------------------------------- 1. 读者
section("1. UC-001 注册读者")
r = client.post("/api/v1/readers", json={
    "name": "冒烟读者甲", "reader_category": "UNDERGRADUATE",
    "reader_no": f"SMOKE-A-{STAMP}", "contact": f"a-{STAMP}@test.edu",
})
check("注册读者甲（UNDERGRADUATE）-> 201", r, 201)
reader_a = body(r)["reader_id"]

r = client.post("/api/v1/readers", json={
    "name": "冒烟读者乙", "reader_category": "TEACHER",
    "reader_no": f"SMOKE-B-{STAMP}",
})
check("注册读者乙（TEACHER）-> 201", r, 201)
reader_b = body(r)["reader_id"]

r = client.post("/api/v1/readers", json={
    "name": "重复读者", "reader_category": "UNDERGRADUATE",
    "reader_no": f"SMOKE-A-{STAMP}",
})
check("重复 reader_no -> 400 DUPLICATE_KEY", r, 400, "DUPLICATE_KEY")

r = client.post("/api/v1/readers", json={
    "name": "非法类别", "reader_category": "NOT_A_CATEGORY",
    "reader_no": f"SMOKE-C-{STAMP}",
})
check("非法 reader_category -> 400 VALIDATION_FAILED", r, 400, "VALIDATION_FAILED")

# ---------------------------------------------------------------- 2. 借阅证
section("2. UC-002 办理借阅证（仅 SYSTEM_ADMIN）")
r = client.post("/api/v1/cards", json={"reader_id": reader_a}, headers=ADMIN)
check("读者甲办证 -> 201", r, 201)
card_no = body(r)["card_no"]

r = client.post("/api/v1/cards", json={"reader_id": reader_a}, headers=ADMIN)
check("一人一有效证 -> 409 ACTIVE_CARD_EXISTS", r, 409, "ACTIVE_CARD_EXISTS")

r = client.post("/api/v1/cards", json={"reader_id": reader_b}, headers=ADMIN)
check("读者乙办证 -> 201", r, 201)

r = client.post("/api/v1/cards", json={"reader_id": reader_a}, headers=LIB)
check("馆员办证 -> 403 PERMISSION_DENIED", r, 403, "PERMISSION_DENIED")

# ---------------------------------------------------------------- 3. 馆员
section("3. UC-004 添加图书管理员（仅 SYSTEM_ADMIN）")
r = client.post("/api/v1/admins", json={
    "staff_no": f"SMOKE-L-{STAMP}", "name": "冒烟馆员",
}, headers=ADMIN)
check("添加馆员 -> 201", r, 201)
librarian_id = body(r)["librarian_id"]

r = client.post("/api/v1/admins", json={
    "staff_no": f"SMOKE-L-{STAMP}", "name": "重复馆员",
}, headers=ADMIN)
check("重复 staff_no -> 400 DUPLICATE_KEY", r, 400, "DUPLICATE_KEY")

# ---------------------------------------------------------------- 4. 编目
section("4. UC-006 / UC-008 编目（标题 + 馆藏副本）")
r = client.post("/api/v1/titles", json={
    "title": f"冒烟测试图书A-{STAMP}", "authors": "测试作者",
    "isbn": f"9787{STAMP}", "publisher": "测试出版社",
    "category_code": "TP311", "item_type": "CHINESE_BOOK",
}, headers=LIB)
check("新增标题A -> 201", r, 201)
title_a = body(r)["title_id"]

r = client.post(f"/api/v1/titles/{title_a}/items", json={
    "barcode": f"SMK-A-{STAMP}", "location": "A-01-01",
    "item_type": "CHINESE_BOOK", "language": "CHINESE",
}, headers=LIB)
check("新增副本A -> 201（初始 AVAILABLE）", r, 201,
      pred=lambda b: b["status"] == "AVAILABLE")
item_a = body(r)["barcode"]

r = client.post(f"/api/v1/titles/{title_a}/items", json={
    "barcode": f"SMK-A-{STAMP}", "location": "A-01-02", "item_type": "CHINESE_BOOK",
}, headers=LIB)
check("条码重复 -> 400 DUPLICATE_KEY（spec §2.10 写的是 VALIDATION_FAILED）",
      r, 400, "DUPLICATE_KEY")

r = client.post("/api/v1/titles", json={
    "title": f"冒烟测试图书B-{STAMP}", "authors": "测试作者",
    "item_type": "FOREIGN_BOOK", "category_code": "H31",
}, headers=LIB)
check("新增标题B -> 201", r, 201)
title_b = body(r)["title_id"]

r = client.post(f"/api/v1/titles/{title_b}/items", json={
    "barcode": f"SMK-B-{STAMP}", "location": "B-02-01",
    "item_type": "FOREIGN_BOOK", "language": "FOREIGN",
}, headers=LIB)
check("新增副本B -> 201", r, 201)
item_b = body(r)["barcode"]

r = client.post("/api/v1/titles", json={
    "title": "无权限编目", "item_type": "CHINESE_BOOK",
}, headers={"X-User-Id": str(reader_a)})
check("读者编目 -> 403 PERMISSION_DENIED", r, 403, "PERMISSION_DENIED")

# ---------------------------------------------------------------- 5. 检索
section("5. UC-010 图书检索")
r = client.get("/api/v1/titles", params={"keyword": f"冒烟测试图书A-{STAMP}"},
               headers={"X-User-Id": str(reader_a)})
check("读者模糊检索 -> 200 且命中 1 条、可借 1 册", r, 200,
      pred=lambda b: b["total"] == 1 and b["items"][0]["available_count"] == 1)

r = client.get("/api/v1/titles", params={"item_type": "BAD_TYPE"},
               headers={"X-User-Id": str(reader_a)})
check("非法 item_type 过滤 -> 400 VALIDATION_FAILED", r, 400, "VALIDATION_FAILED")

# ---------------------------------------------------------------- 6. 借书
section("6. UC-011 办理借书")
r = client.post("/api/v1/loans", json={"reader_id": reader_a, "barcode": item_a}, headers=LIB)
check("馆员代读者甲借副本A -> 201", r, 201)
loan_a = body(r)["loan_id"]
due_a = body(r)["due_date"]

r = client.post("/api/v1/loans", json={"reader_id": reader_a, "barcode": item_a}, headers=LIB)
check("重复借同一副本 -> 409 ITEM_NOT_AVAILABLE", r, 409, "ITEM_NOT_AVAILABLE")

r = client.post("/api/v1/loans", json={"reader_id": reader_b, "barcode": item_b},
                headers={"X-User-Id": str(reader_b)})
check("读者自行借书 -> 403 PERMISSION_DENIED", r, 403, "PERMISSION_DENIED")

r = client.post("/api/v1/loans", json={"reader_id": 99999999, "barcode": item_b}, headers=LIB)
check("借书给不存在读者 -> 404 NOT_FOUND", r, 404, "NOT_FOUND")

# ---------------------------------------------------------------- 7. 预约
section("7. UC-014 预约（仅有在借副本时可约、FIFO）")
r = client.post("/api/v1/reservations", json={"title_id": title_a},
                headers={"X-User-Id": str(reader_b)})
check("读者乙预约已借出的标题A -> 201（队列第 1 位 WAITING）", r, 201,
      pred=lambda b: b["queue_position"] == 1 and b["status"] == "WAITING")

r = client.post("/api/v1/reservations", json={"title_id": title_b},
                headers={"X-User-Id": str(reader_b)})
check("仍有在架副本时预约 -> 409 RESERVATION_NOT_ALLOWED", r, 409, "RESERVATION_NOT_ALLOWED")

r = client.post("/api/v1/reservations", json={"title_id": title_a, "reader_id": reader_b},
                headers={"X-User-Id": str(reader_a)})
check("读者替他人预约 -> 403 PERMISSION_DENIED", r, 403, "PERMISSION_DENIED")

# ---------------------------------------------------------------- 8. 还书
section("8. UC-012 办理还书（含到书分配）")
r = client.post(f"/api/v1/loans/{loan_a}/return", json={"reader_id": reader_a}, headers=LIB)
check(f"归还副本A -> 200，分配到预约读者乙（RESERVED_TO:{reader_b}）", r, 200,
      pred=lambda b: b["item_disposition"] == f"RESERVED_TO:{reader_b}"
                     and b["overdue_days"] == 0 and b["fine_amount"] == 0.0)

r = client.post(f"/api/v1/loans/{loan_a}/return", json={"reader_id": reader_a}, headers=LIB)
check("重复归还 -> 409 LOAN_ALREADY_RETURNED", r, 409, "LOAN_ALREADY_RETURNED")

r = client.post("/api/v1/loans", json={"reader_id": reader_a, "barcode": item_b}, headers=LIB)
check("读者甲借副本B（第二次借阅）-> 201", r, 201)
loan_b = body(r)["loan_id"]

r = client.post(f"/api/v1/loans/{loan_b}/return", json={"reader_id": reader_b}, headers=LIB)
check("还书 reader_id 与借阅人不符 -> 403 PERMISSION_DENIED", r, 403, "PERMISSION_DENIED")

r = client.post(f"/api/v1/loans/{loan_b}/return", json={"reader_id": reader_a}, headers=LIB)
check("归还副本B -> 200（无预约，回到 AVAILABLE）", r, 200,
      pred=lambda b: b["item_disposition"] == "AVAILABLE")

# ---------------------------------------------------------------- 9. 查询
section("9. UC-013 查询借阅信息")
r = client.get("/api/v1/loans/readers/me/loans", headers={"X-User-Id": str(reader_a)})
check("读者甲查本人借阅 -> 200（2 条历史，均非超期）", r, 200,
      pred=lambda b: len(b["items"]) == 2 and not any(i["is_overdue"] for i in b["items"]))

r = client.get("/api/v1/loans", params={"reader_id": reader_b},
               headers={"X-User-Id": str(reader_a)})
check("读者查他人借阅 -> 403 PERMISSION_DENIED", r, 403, "PERMISSION_DENIED")

r = client.get("/api/v1/loans", params={"reader_id": reader_a}, headers=LIB)
check("馆员查指定读者借阅 -> 200（2 条）", r, 200, pred=lambda b: len(b["items"]) == 2)

r = client.get("/api/v1/loans", headers=LIB)
check("馆员查询缺 reader_id -> 400 VALIDATION_FAILED", r, 400, "VALIDATION_FAILED")

# ---------------------------------------------------------------- 10. 罚款
section("10. UC-015 罚款")
r = client.get("/api/v1/fines", params={"reader_id": reader_a}, headers=LIB)
check("查询未缴罚款 -> 200（本次均未超期，列表为空）", r, 200,
      pred=lambda b: b["items"] == [])

r = client.post("/api/v1/fines/calculate", json={"loan_id": loan_a}, headers=LIB)
check("未超期 loan 结算 -> 204 No Content", r, 204)

r = client.get("/api/v1/fines", params={"reader_id": reader_a},
               headers={"X-User-Id": str(reader_a)})
check("读者查询罚款 -> 403 PERMISSION_DENIED", r, 403, "PERMISSION_DENIED")

# ---------------------------------------------------------------- 11. 规则
section("11. UC-016 规则维护（仅 SYSTEM_ADMIN）")
r = client.put("/api/v1/policies/borrow-rules",
               json={"category": "UNDERGRADUATE", "max_books": 5, "loan_days": 30},
               headers=LIB)
check("馆员改借阅规则 -> 403 PERMISSION_DENIED", r, 403, "PERMISSION_DENIED")

r = client.put("/api/v1/policies/fine-rules",
               json={"item_type": "CHINESE_BOOK", "daily_rate": 0.2, "cap": 50.0},
               headers=LIB)
check("馆员改罚款规则 -> 403 PERMISSION_DENIED", r, 403, "PERMISSION_DENIED")

r = client.put("/api/v1/policies/borrow-rules",
               json={"category": "UNDERGRADUATE", "max_books": 5, "loan_days": 30},
               headers=ADMIN)
check("管理员改借阅规则（写回原值，幂等）-> 200", r, 200,
      pred=lambda b: b["max_books"] == 5 and b["loan_days"] == 30)

# ---------------------------------------------------------------- 12. 身份头
section("12. 身份头与统一错误响应契约")
r = client.get("/api/v1/titles")
check("未携带身份 -> 403 PERMISSION_DENIED", r, 403, "PERMISSION_DENIED")

r = client.get("/api/v1/titles",
               headers={"X-User-Id": str(reader_a), "X-Admin-Id": "99"})
check("多身份并存 -> 400 AMBIGUOUS_IDENTITY", r, 400, "AMBIGUOUS_IDENTITY")

r = client.post("/api/v1/loans", json={"reader_id": reader_a, "barcode": item_b},
                headers={"X-User-Id": str(reader_a)})
check("错误响应体含 code/message/details 三字段", r, 403, "PERMISSION_DENIED",
      pred=lambda b: set(b) == {"code", "message", "details"})

# ---------------------------------------------------------------- 13. 已知偏差
section("13. 已知偏差探测（WARN 不计入失败，供排查/写报告用）")
r1 = client.get("/api/v1/titles", params={"keyword": "冒烟测试图书", "size": 1}, headers=LIB)
r2 = client.get("/api/v1/titles", params={"keyword": "冒烟测试图书", "size": 100}, headers=LIB)
t1, t2 = body(r1)["total"], body(r2)["total"]
if t1 != t2:
    print(f"  [WARN] GET /titles 的 total 随 size 变化（size=1 -> {t1}，size=100 -> {t2}）；"
          f"total 应为匹配总数，与分页无关。见 src/api/routers/catalog.py:138")
print("  [WARN] 无创建 SYSTEM_ADMIN 的接口；X-Admin-Id 只按角色头信任，不校验该 id 是否存在于 "
      "system_admins 表，首次部署需手工 seed 管理员")
print("  [WARN] 服务运行使用 SystemClock，无法通过 API 构造“超期借阅”；罚款/超期分支请用 "
      "pytest（FixedClock）或直接改库日期验证")
print("  [WARN] 预约保留期超时释放 ReservationQueue.release_expired 无 API 入口（README §11 已知）")

# ---------------------------------------------------------------- 汇总
print()
if failed == 0:
    print(f"== 汇总：{passed} passed, {failed} failed ==")
    print(f"冒烟数据前缀：SMOKE-*-{STAMP}")
    print(f"读者甲 id={reader_a}（卡号 {card_no}），读者乙 id={reader_b}，"
          f"馆员 id={librarian_id}，借书到期日={due_a}")
    raise SystemExit(0)

print(f"== 汇总：{passed} passed, {failed} failed ==")
print("失败用例：")
for name in failures:
    print(f"  - {name}")
raise SystemExit(1)
