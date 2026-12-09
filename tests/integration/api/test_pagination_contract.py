"""T10 分页契约集成测试：列表接口统一返回 ``{items,total,page,size}``。

依据：团队任务文档 T10「统一分页」；specs/14-api-spec.md §2.3（查询图书）。
``GET /api/v1/titles`` 是本次契约的参考实现，其余列表接口在 T13–T21 按同一形状补齐。
"""

from __future__ import annotations

from fastapi.testclient import TestClient

TITLE_KEYWORD = "PAGE-"


def _create_titles(client: TestClient, count: int) -> None:
    for i in range(count):
        resp = client.post(
            "/api/v1/titles",
            json={
                "title": f"{TITLE_KEYWORD}{i:02d}",
                "authors": "契约测试",
                "isbn": f"978000000{i:04d}",
                "publisher": "契约出版社",
                "category_code": "TP",
                "item_type": "CHINESE_BOOK",
            },
            headers={"X-Librarian-Id": "1"},
        )
        assert resp.status_code == 201, resp.text


def _page(client: TestClient, page: int, size: int = 10) -> dict:
    resp = client.get(
        "/api/v1/titles",
        params={"keyword": TITLE_KEYWORD, "page": page, "size": size},
        headers={"X-User-Id": "1"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_titles_page_shape_and_total(client: TestClient):
    _create_titles(client, 25)

    body = _page(client, page=1)
    assert set(body) == {"items", "total", "page", "size"}
    assert body["total"] == 25  # total 是匹配总数，不是当前页条数
    assert body["page"] == 1
    assert body["size"] == 10
    assert len(body["items"]) == 10


def test_titles_total_stable_across_pages(client: TestClient):
    _create_titles(client, 25)

    last = _page(client, page=3)
    assert last["total"] == 25
    assert len(last["items"]) == 5

    empty = _page(client, page=4)
    assert empty["total"] == 25
    assert empty["items"] == []


def test_titles_empty_result_is_200_not_404(client: TestClient):
    resp = client.get(
        "/api/v1/titles",
        params={"keyword": "不存在的书名-ZZ"},
        headers={"X-User-Id": "1"},
    )
    body = resp.json()
    assert resp.status_code == 200
    assert body["items"] == []
    assert body["total"] == 0


def test_titles_default_page_size(client: TestClient):
    body = client.get(
        "/api/v1/titles", params={"keyword": TITLE_KEYWORD}, headers={"X-User-Id": "1"}
    ).json()
    assert body["page"] == 1
    assert body["size"] == 20
