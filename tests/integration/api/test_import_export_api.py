"""T21 导入导出接口集成测试。

依据：`docs/api/T10-接口契约-v1.md` §5.10；`docs/team/D-D1-接口缺口清单-给B.md` §3.11。
"""

from __future__ import annotations

from fastapi.testclient import TestClient

BASE = "/api/v1"
ADMIN = {"X-Admin-Id": "1"}
LIBS = {"X-Librarian-Id": "1"}

READERS_CSV = (
    "reader_no,name,reader_category,contact,grade,department\n"
    "T21-1,导入甲,UNDERGRADUATE,13800000001,2024级,\n"
    "T21-2,导入乙,TEACHER,13800000002,,计算机学院\n"
)


def _upload(client: TestClient, path: str, filename: str, content: str):
    # T21 临时传输层：原始 CSV 请求体（无 python-multipart 依赖）
    return client.post(
        path,
        params={"filename": filename},
        content=content.encode("utf-8"),
        headers={**ADMIN, "Content-Type": "text/csv"},
    )


def test_import_readers_multipart(client: TestClient):
    """契约标准形式：multipart/form-data + file 字段（不依赖 python-multipart）。"""
    resp = client.post(
        f"{BASE}/admin/import/readers",
        files={"file": ("multipart.csv", READERS_CSV.encode("utf-8"), "text/csv")},
        headers=ADMIN,
    )
    body = resp.json()
    assert resp.status_code == 200, body
    assert body["status"] == "SUCCESS"
    assert body["file_name"] == "multipart.csv"
    assert body["success_rows"] == 2


# ---------------------------------------------------------------- 模板
def test_download_templates(client: TestClient):
    readers = client.get(f"{BASE}/admin/import/template?target=readers", headers=ADMIN)
    assert readers.status_code == 200
    assert "text/csv" in readers.headers["content-type"]
    assert readers.text.lstrip("\ufeff").splitlines()[0].startswith("reader_no,name")

    items = client.get(f"{BASE}/admin/import/template?target=items", headers=ADMIN)
    assert items.status_code == 200
    assert "title_id,barcode" in items.text


# ---------------------------------------------------------------- 导入
def test_import_readers_success(client: TestClient):
    resp = _upload(client, f"{BASE}/admin/import/readers", "readers.csv", READERS_CSV)
    body = resp.json()
    assert resp.status_code == 200, body
    assert body["status"] == "SUCCESS"
    assert body["total_rows"] == 2 and body["success_rows"] == 2
    assert body["failed_rows"] == 0
    assert body["target_table"] == "readers"

    listing = client.get(f"{BASE}/readers?keyword=T21-", headers=LIBS).json()
    assert listing["total"] == 2


def test_import_readers_invalid_batch_is_atomic(client: TestClient):
    bad_csv = (
        "reader_no,name,reader_category\n"
        "T21-OK,合规读者,UNDERGRADUATE\n"
        "T21-BAD,非法分类,NOT_A_CATEGORY\n"
    )
    resp = _upload(client, f"{BASE}/admin/import/readers", "bad.csv", bad_csv)
    body = resp.json()
    assert resp.status_code == 200, body
    assert body["status"] == "FAILED"
    assert body["failed_rows"] == 2
    assert body["errors"] and body["errors"][0]["field"] == "reader_category"

    # 整批回滚：合规行也不应入库
    listing = client.get(f"{BASE}/readers?keyword=T21-OK", headers=LIBS).json()
    assert listing["total"] == 0


def test_import_readers_duplicate_in_file(client: TestClient):
    dup = (
        "reader_no,name,reader_category\n"
        "T21-DUP,重复甲,UNDERGRADUATE\n"
        "T21-DUP,重复乙,UNDERGRADUATE\n"
    )
    body = _upload(client, f"{BASE}/admin/import/readers", "dup.csv", dup).json()
    assert body["status"] == "FAILED"
    assert any("已存在" in row["reason"] for row in body["errors"])


def test_import_items_success(client: TestClient):
    title = client.post(
        f"{BASE}/titles", json={"title": "T21 导入书", "item_type": "CHINESE_BOOK"}, headers=LIBS
    ).json()
    csv_text = (
        "title_id,barcode,location,item_type\n"
        f"{title['title_id']},T21-ITEM-1,A-09,CHINESE_BOOK\n"
    )
    body = _upload(client, f"{BASE}/admin/import/items", "items.csv", csv_text).json()
    assert body["status"] == "SUCCESS"
    assert body["target_table"] == "library_items"

    item = client.get(f"{BASE}/items/by-barcode/T21-ITEM-1", headers=LIBS).json()
    assert item["title"] == "T21 导入书"


def test_import_items_missing_title(client: TestClient):
    csv_text = "title_id,barcode,location,item_type\n999999,T21-X,A-09,CHINESE_BOOK\n"
    body = _upload(client, f"{BASE}/admin/import/items", "items.csv", csv_text).json()
    assert body["status"] == "FAILED"
    assert body["errors"][0]["field"] == "title_id"


# ---------------------------------------------------------------- 日志
def test_import_logs_list(client: TestClient):
    _upload(client, f"{BASE}/admin/import/readers", "readers.csv", READERS_CSV)

    body = client.get(f"{BASE}/admin/import/logs", headers=ADMIN).json()
    assert set(body) == {"items", "total", "page", "size"}
    assert body["total"] == 1
    log = body["items"][0]
    assert log["file_name"] == "readers.csv"
    assert log["status"] == "SUCCESS"
    assert log["errors"] == []


# ---------------------------------------------------------------- 导出
def test_export_csv(client: TestClient):
    _upload(client, f"{BASE}/admin/import/readers", "readers.csv", READERS_CSV)

    readers = client.get(f"{BASE}/admin/export/readers", headers=ADMIN)
    assert readers.status_code == 200
    assert "text/csv" in readers.headers["content-type"]
    assert "reader_no" in readers.text
    assert "T21-1" in readers.text

    loans = client.get(f"{BASE}/admin/export/loans", headers=ADMIN)
    assert loans.status_code == 200
    assert "loan_id" in loans.text

    assert client.get(f"{BASE}/admin/export/nope", headers=ADMIN).status_code == 400


# ---------------------------------------------------------------- 权限
def test_import_export_requires_admin(client: TestClient):
    assert client.get(f"{BASE}/admin/import/logs", headers=LIBS).status_code == 403
    assert client.get(f"{BASE}/admin/export/readers", headers=LIBS).status_code == 403
    assert client.get(f"{BASE}/admin/import/template", headers=LIBS).status_code == 403
