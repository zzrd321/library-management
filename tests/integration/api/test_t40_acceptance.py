"""T40 接口验收测试（E 独立编写，不修改 B 的实现）。

设计原则
--------
1. **只断言契约层**：状态码、业务码 `code`、分页 `items/total/page/size`、以及**直连库的事实**；
   不依赖中文文案、不依赖实现内部字段名，避免 B 后续重构导致大面积返工。
2. **JWT 为主路径**：旧的身份头（X-User-Id 等）只作兼容通道，本文件一律用 Bearer token。
3. **自建数据**：账号、书目、副本、借阅都在本文件内建，不依赖开发库种子。
4. 对应 `docs/qa/02-测试用例表.md` 的用例编号写在每个测试的 docstring 里，便于追溯。

运行：``pytest tests/integration/api/test_t40_acceptance.py -q``
"""

from __future__ import annotations

from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from src.infrastructure.orm_models.book_title import BookTitleORM
from src.infrastructure.orm_models.borrow_card import BorrowCardORM
from src.infrastructure.orm_models.librarian import LibrarianORM
from src.infrastructure.orm_models.library_item import LibraryItemORM
from src.infrastructure.orm_models.loan import LoanORM
from src.infrastructure.orm_models.reader import ReaderORM
from src.infrastructure.orm_models.reservation import ReservationORM
from src.infrastructure.orm_models.system_admin import SystemAdminORM
from src.infrastructure.security import create_access_token, hash_password
from src.domain.common.enums import Role

API = "/api/v1"
TODAY = date(2026, 10, 1)  # conftest 注入的 FixedClock

PASSWORDS = {"admin": "admin123", "librarian": "lib123", "reader": "123456"}
ACCOUNTS = {"admin": "admin", "librarian": "lib01", "reader": "2024001"}


# ---------------------------------------------------------------------------
# fixtures：账号 / token / 授权头
# ---------------------------------------------------------------------------
@pytest.fixture
def accounts(session):
    """三种角色各建一个可登录账号（口令 bcrypt 入库，与生产同一算法）。"""
    session.add(
        SystemAdminORM(
            id=901,
            staff_no="admin",
            name="系统管理员",
            role="SYSTEM_ADMIN",
            password_hash=hash_password(PASSWORDS["admin"]),
            created_at=datetime(2026, 1, 1, 8, 0),
        )
    )
    session.add(
        LibrarianORM(
            id=902,
            staff_no="lib01",
            name="馆员甲",
            role="LIBRARIAN",
            password_hash=hash_password(PASSWORDS["librarian"]),
            created_at=datetime(2026, 1, 1, 8, 0),
        )
    )
    session.add(
        ReaderORM(
            id=903,
            reader_no="2024001",
            name="读者甲",
            reader_category="UNDERGRADUATE",
            contact="13800000001",
            registered_at=date(2026, 1, 1),
            password_hash=hash_password(PASSWORDS["reader"]),
        )
    )
    session.commit()
    yield ACCOUNTS


def _login(client: TestClient, account: str, password: str):
    return client.post(f"{API}/auth/login", json={"account": account, "password": password})


@pytest.fixture
def tokens(client, accounts):
    """三种角色真实走一次 /auth/login，返回登录响应体。"""
    out = {}
    for role, account in accounts.items():
        resp = _login(client, account, PASSWORDS[role])
        assert resp.status_code == 200, f"{role} 登录失败: {resp.text}"
        out[role] = resp.json()
    return out


def auth(tokens, role: str) -> dict:
    return {"Authorization": f"Bearer {tokens[role]['token']}"}


@pytest.fixture
def reader_id(accounts) -> int:
    return 903


def _make_title(session, *, title_id: int, name: str = "测试书目") -> BookTitleORM:
    obj = BookTitleORM(
        id=title_id,
        title=name,
        authors="测试作者",
        item_type="CHINESE_BOOK",
        created_at=datetime(2026, 1, 1, 8, 0),
    )
    session.add(obj)
    session.flush()
    return obj


def _make_item(session, *, item_id: int, barcode: str, title_id: int, status="AVAILABLE"):
    obj = LibraryItemORM(
        id=item_id,
        barcode=barcode,
        title_id=title_id,
        item_type="CHINESE_BOOK",
        status=status,
    )
    session.add(obj)
    session.flush()
    return obj


def _make_card(session, *, card_id: int, card_no: str, reader_id: int, status="ACTIVE"):
    obj = BorrowCardORM(
        id=card_id,
        card_no=card_no,
        reader_id=reader_id,
        status=status,
        issued_at=date(2026, 1, 1),
        updated_at=date(2026, 1, 1),
    )
    session.add(obj)
    session.flush()
    return obj


# ---------------------------------------------------------------------------
# TC-019 ~ TC-027 认证与鉴权
# ---------------------------------------------------------------------------
def test_tc019_login_three_roles(client, tokens):
    """TC-019 三角色登录成功：返回 token/role/id/name，token 有 8 小时有效期。"""
    expected = {"admin": "SYSTEM_ADMIN", "librarian": "LIBRARIAN", "reader": "READER"}
    for role, body in tokens.items():
        assert body["role"] == expected[role]
        assert body["token"]
        assert body["id"] > 0
        import jwt as pyjwt

        claims = pyjwt.decode(body["token"], options={"verify_signature": False})
        assert claims["exp"] - claims["iat"] == 8 * 3600


def test_tc020_tc021_login_falures_are_uniform(client, accounts):
    """TC-020/TC-021 口令错误与账号不存在都返回 401，且错误码一致（不泄露账号是否存在）。"""
    wrong_pwd = _login(client, "admin", "wrong-password")
    unknown = _login(client, "no-such-account", "whatever")
    assert wrong_pwd.status_code == 401
    assert unknown.status_code == 401
    assert wrong_pwd.json()["code"] == unknown.json()["code"]
    assert "token" not in wrong_pwd.json()


def test_tc022_no_token_rejected(client, accounts):
    """TC-022 无 token 访问受保护接口 → 401。"""
    resp = client.get(f"{API}/readers")
    assert resp.status_code == 401
    assert resp.json()["code"] in {"UNAUTHORIZED", "NOT_AUTHENTICATED"}


def test_tc023_expired_token_rejected(client, accounts):
    """TC-023 过期 token → 401。"""
    token = create_access_token(
        account_id=902, role=Role.LIBRARIAN, name="馆员甲", account="lib01", expires_hours=-1
    )
    resp = client.get(f"{API}/readers", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401


def test_tc024_tampered_token_rejected(client, tokens):
    """TC-024 篡改 token 末位 → 401。"""
    token = tokens["librarian"]["token"]
    tampered = token[:-2] + ("a" if token[-2] != "a" else "b") + token[-1]
    resp = client.get(f"{API}/readers", headers={"Authorization": f"Bearer {tampered}"})
    assert resp.status_code == 401


def test_tc025_me_returns_identity(client, tokens, reader_id):
    """TC-025 /auth/me 返回当前身份，读者额外带 reader_id/reader_no。"""
    me = client.get(f"{API}/auth/me", headers=auth(tokens, "reader"))
    assert me.status_code == 200
    body = me.json()
    assert body["role"] == "READER"
    assert body["reader_id"] == reader_id
    assert body["reader_no"] == "2024001"

    admin_me = client.get(f"{API}/auth/me", headers=auth(tokens, "admin"))
    assert admin_me.status_code == 200
    assert admin_me.json()["role"] == "SYSTEM_ADMIN"


def test_tc026_reader_forbidden_on_privileged_endpoints(client, tokens, reader_id):
    """TC-026 读者调用馆员/管理员接口一律 403（且不产生写入）。"""
    headers = auth(tokens, "reader")
    get_urls = [f"{API}/readers", f"{API}/stats/overview", f"{API}/policies/borrow-rules"]
    for url in get_urls:
        resp = client.get(url, headers=headers)
        assert resp.status_code == 403, f"GET {url} 期望 403，实际 {resp.status_code}: {resp.text}"
        assert resp.json()["code"] in {"PERMISSION_DENIED", "FORBIDDEN"}

    borrow = client.post(
        f"{API}/loans", json={"reader_id": reader_id, "barcode": "ANY"}, headers=headers
    )
    assert borrow.status_code == 403, f"读者不得发起借书，实际 {borrow.status_code}: {borrow.text}"


# ---------------------------------------------------------------------------
# TC-028 ~ TC-035 读者管理
# ---------------------------------------------------------------------------
@pytest.fixture
def many_readers(session, accounts):
    """在已有 1 个账号读者基础上再补 24 个，共 25 个，用于分页断言。"""
    for i in range(1, 25):
        session.add(
            ReaderORM(
                id=1000 + i,
                reader_no=f"P{i:04d}",
                name=f"分页读者{i}",
                reader_category="UNDERGRADUATE",
                contact=f"1390000{i:04d}",
                registered_at=date(2026, 1, 1),
            )
        )
    session.commit()
    return 25


def test_tc028_pagination_total_and_items(client, tokens, many_readers):
    """TC-028 分页：items 条数、total 为筛选后总数、page/size 回显正确。"""
    headers = auth(tokens, "librarian")
    p1 = client.get(f"{API}/readers", params={"page": 1, "size": 20}, headers=headers)
    assert p1.status_code == 200
    body = p1.json()
    assert body["total"] == many_readers
    assert len(body["items"]) == 20
    assert body["page"] == 1 and body["size"] == 20

    p2 = client.get(f"{API}/readers", params={"page": 2, "size": 20}, headers=headers)
    assert p2.status_code == 200
    assert len(p2.json()["items"]) == many_readers - 20
    assert p2.json()["total"] == many_readers


def test_tc029_pagination_edge_cases(client, tokens, many_readers):
    """TC-029 越界页返回 200 空数组；size 越界被参数校验拒绝。"""
    headers = auth(tokens, "librarian")
    far = client.get(f"{API}/readers", params={"page": 99, "size": 20}, headers=headers)
    assert far.status_code == 200
    assert far.json()["items"] == []
    assert far.json()["total"] == many_readers

    # B 的错误处理把参数校验失败统一映射为 400 VALIDATION_FAILED（而非 FastAPI 默认 422），
    # 与 `docs/qa/01-测试计划.md` §5「校验失败 400」一致，故此处断言 400。
    too_big = client.get(f"{API}/readers", params={"size": 500}, headers=headers)
    assert too_big.status_code == 400, too_big.text
    assert too_big.json()["code"] == "VALIDATION_FAILED"

    bad_page = client.get(f"{API}/readers", params={"page": 0}, headers=headers)
    assert bad_page.status_code == 400, bad_page.text


def test_tc030_keyword_search_total(client, tokens, many_readers):
    """TC-030 关键词命中时 total 为筛选后总数，而非全表数。"""
    headers = auth(tokens, "librarian")
    hit = client.get(f"{API}/readers", params={"keyword": "分页读者1"}, headers=headers)
    assert hit.status_code == 200
    body = hit.json()
    assert body["total"] < many_readers
    assert all("分页读者1" in row["name"] for row in body["items"])


def test_tc033_update_reader_persists(client, tokens, session, reader_id):
    """TC-033 编辑读者后，库中字段确实变了（不只看响应）。"""
    resp = client.put(
        f"{API}/readers/{reader_id}",
        json={"name": "读者甲改", "contact": "13800000009"},
        headers=auth(tokens, "librarian"),
    )
    assert resp.status_code == 200
    row = session.execute(
        text("SELECT name, contact FROM readers WHERE id = :i"), {"i": reader_id}
    ).one()
    assert row[0] == "读者甲改"
    assert row[1] == "13800000009"


def test_tc034_delete_reader_is_logical(client, tokens, session, reader_id):
    """TC-034 删除读者为逻辑删除：列表不再出现，行仍在，历史借阅可查。"""
    _make_card(session, card_id=801, card_no="C9001", reader_id=reader_id)
    _make_title(session, title_id=801)
    _make_item(session, item_id=801, barcode="B9001", title_id=801)
    session.add(
        LoanORM(
            id=801,
            reader_id=reader_id,
            item_id=801,
            borrowed_at=date(2025, 12, 1),
            due_date=date(2025, 12, 31),
            returned_at=date(2026, 1, 5),
            status="RETURNED",
            operator_id=902,
            operator_role="LIBRARIAN",
            created_at=datetime(2025, 12, 1, 9, 0),
        )
    )
    session.commit()

    resp = client.delete(f"{API}/readers/{reader_id}", headers=auth(tokens, "admin"))
    assert resp.status_code in {200, 204}

    listed = client.get(f"{API}/readers", params={"keyword": "2024001"}, headers=auth(tokens, "librarian"))
    assert listed.status_code == 200
    assert listed.json()["total"] == 0

    row = session.execute(
        text("SELECT deleted FROM readers WHERE id = :i"), {"i": reader_id}
    ).scalar()
    assert row == 1

    history = session.execute(
        text("SELECT COUNT(*) FROM loans WHERE reader_id = :i"), {"i": reader_id}
    ).scalar()
    assert history == 1, "逻辑删除不得影响历史借阅（BR-014）"


def test_tc035_reader_no_reusable_after_delete(client, tokens, session, reader_id):
    """TC-035 逻辑删除后同一学号可再次注册（生成列唯一索引回归，T04 决策 2）。"""
    client.delete(f"{API}/readers/{reader_id}", headers=auth(tokens, "admin"))
    again = client.post(
        f"{API}/readers",
        json={
            "reader_no": "2024001",
            "name": "读者甲二次",
            "reader_category": "POSTGRADUATE",
            "contact": "13800000002",
        },
        headers=auth(tokens, "librarian"),
    )
    assert again.status_code in {200, 201}, again.text
    count = session.execute(
        text("SELECT COUNT(*) FROM readers WHERE reader_no = '2024001'")
    ).scalar()
    assert count == 2


# ---------------------------------------------------------------------------
# TC-038 ~ TC-042 借阅证
# ---------------------------------------------------------------------------
def test_tc038_duplicate_active_card(client, tokens, session, reader_id):
    """TC-038 同一读者已有有效证时再次办证 → 409（一人一有效证，BR-001）。"""
    _make_card(session, card_id=802, card_no="C9002", reader_id=reader_id)
    session.commit()
    resp = client.post(
        f"{API}/cards", json={"reader_id": reader_id}, headers=auth(tokens, "admin")
    )
    assert resp.status_code == 409
    assert resp.json()["code"]


def test_tc041_reissue_after_cancel(client, tokens, session, reader_id):
    """TC-041 注销后重办成功（active_reader_id 生成列回归）。"""
    _make_card(session, card_id=803, card_no="C9003", reader_id=reader_id)
    session.commit()

    cancelled = client.delete(f"{API}/cards/803", headers=auth(tokens, "admin"))
    assert cancelled.status_code in {200, 204}, cancelled.text

    reissued = client.post(
        f"{API}/cards", json={"reader_id": reader_id}, headers=auth(tokens, "admin")
    )
    assert reissued.status_code in {200, 201}, reissued.text
    active = session.execute(
        text(
            "SELECT COUNT(*) FROM borrow_cards "
            "WHERE reader_id = :i AND status <> 'CANCELLED' AND deleted = 0"
        ),
        {"i": reader_id},
    ).scalar()
    assert active == 1


# ---------------------------------------------------------------------------
# TC-048 ~ TC-050 副本与检索
# ---------------------------------------------------------------------------
def test_tc049_duplicate_barcode_conflict(client, tokens, session):
    """TC-049 重复条码新增副本 → 409 DUPLICATE_KEY（T12 错误映射）。"""
    _make_title(session, title_id=802)
    _make_item(session, item_id=802, barcode="B9002", title_id=802)
    session.commit()
    resp = client.post(
        f"{API}/titles/802/items",
        json={"barcode": "B9002", "item_type": "CHINESE_BOOK", "location": "A区1排"},
        headers=auth(tokens, "librarian"),
    )
    assert resp.status_code == 409, resp.text
    assert resp.json()["code"] == "DUPLICATE_KEY", resp.text


def test_tc048_delete_borrowed_item_rejected(client, tokens, session, reader_id):
    """TC-048 在借副本不可剔除 → 409（BR-006）。"""
    _make_card(session, card_id=804, card_no="C9004", reader_id=reader_id)
    _make_title(session, title_id=803)
    _make_item(session, item_id=803, barcode="B9003", title_id=803, status="BORROWED")
    session.commit()
    resp = client.delete(f"{API}/items/803", headers=auth(tokens, "librarian"))
    assert resp.status_code == 409


def test_tc050_search_empty_returns_200(client, tokens):
    """TC-050 检索无命中返回 200 + 空数组（不是 404）。"""
    resp = client.get(
        f"{API}/titles", params={"keyword": "绝对不存在的书名XYZ"}, headers=auth(tokens, "reader")
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["items"] == []
    assert body["total"] == 0


# ---------------------------------------------------------------------------
# TC-061 预约
# ---------------------------------------------------------------------------
def test_tc061_cancel_then_reserve_again(client, tokens, session, reader_id):
    """TC-061 取消预约后可再次预约同一标题（active_key 生成列回归）。"""
    _make_card(session, card_id=805, card_no="C9005", reader_id=reader_id)
    _make_title(session, title_id=804)
    _make_item(session, item_id=804, barcode="B9004", title_id=804, status="BORROWED")
    session.commit()

    first = client.post(
        f"{API}/reservations",
        json={"title_id": 804, "reader_id": reader_id},
        headers=auth(tokens, "reader"),
    )
    assert first.status_code in {200, 201}, first.text
    reservation_id = first.json()["reservation_id"]

    cancelled = client.post(
        f"{API}/reservations/{reservation_id}/cancel", headers=auth(tokens, "reader")
    )
    assert cancelled.status_code in {200, 204}, cancelled.text

    again = client.post(
        f"{API}/reservations",
        json={"title_id": 804, "reader_id": reader_id},
        headers=auth(tokens, "reader"),
    )
    assert again.status_code in {200, 201}, again.text


# ---------------------------------------------------------------------------
# TC-066 / TC-067 / TC-068 罚款
# ---------------------------------------------------------------------------
@pytest.fixture
def overdue_loan(session, accounts, reader_id):
    """构造一条逾期 30 天的在借记录（中文图书 0.20 元/天 → 6.00 元）。"""
    _make_card(session, card_id=806, card_no="C9006", reader_id=reader_id)
    _make_title(session, title_id=805)
    _make_item(session, item_id=805, barcode="B9005", title_id=805, status="BORROWED")
    session.add(
        LoanORM(
            id=805,
            reader_id=reader_id,
            item_id=805,
            borrowed_at=date(2026, 8, 1),
            due_date=date(2026, 9, 1),
            status="ACTIVE",
            operator_id=902,
            operator_role="LIBRARIAN",
            created_at=datetime(2026, 8, 1, 9, 0),
        )
    )
    session.commit()
    return 805


@pytest.fixture
def generated_fine(client, tokens, session, overdue_loan):
    """走真实流程：逾期在借 → 归还（BR-013 自动生成罚款）→ 取罚款 id。

    注意：``POST /fines/calculate`` 只接受**已归还**的借阅（返回 409 LOAN_NOT_RETURNED），
    因此不能用它凭空结算在借记录；真实路径是归还时自动生成。
    """
    ret = client.post(
        f"{API}/loans/{overdue_loan}/return",
        json={"reader_id": 903},
        headers=auth(tokens, "librarian"),
    )
    assert ret.status_code in {200, 201}, ret.text

    row = session.execute(
        text("SELECT id, amount_cents, status, paid_at FROM fine_records WHERE loan_id = :l"),
        {"l": overdue_loan},
    ).one_or_none()
    assert row is not None, f"逾期归还必须自动生成罚款（BR-013）；归还响应={ret.text}"
    fine_id, amount_cents, status, paid_at = row
    return {"fine_id": fine_id, "amount_cents": amount_cents, "status": status, "paid_at": paid_at}


def test_tc066_tc068_return_generates_fine_then_pay(client, tokens, session, generated_fine):
    """TC-066/TC-068 逾期 30 天归还自动生成 600 分（6.00 元）罚款；缴纳后 PAID 且 paid_at 非空。"""
    assert generated_fine["amount_cents"] == 600, (
        f"30 天 × 中文图书 20 分/天 = 600 分，实际 {generated_fine['amount_cents']}"
    )
    assert generated_fine["status"] == "UNPAID"
    assert generated_fine["paid_at"] is None

    paid = client.post(
        f"{API}/fines/{generated_fine['fine_id']}/pay", headers=auth(tokens, "librarian")
    )
    assert paid.status_code in {200, 201}, paid.text
    body = paid.json()
    assert body["status"] == "PAID"
    assert body["paid_at"], "缴纳后 paid_at 必须写入"

    db_status, db_paid_at = session.execute(
        text("SELECT status, paid_at FROM fine_records WHERE id = :i"),
        {"i": generated_fine["fine_id"]},
    ).one()
    assert db_status == "PAID"
    assert db_paid_at is not None


def test_tc067_double_pay_conflict(client, tokens, generated_fine):
    """TC-067 重复缴纳 → 409，且不覆盖首次 paid_at。"""
    first = client.post(
        f"{API}/fines/{generated_fine['fine_id']}/pay", headers=auth(tokens, "librarian")
    )
    assert first.status_code in {200, 201}, first.text
    first_paid_at = first.json()["paid_at"]

    second = client.post(
        f"{API}/fines/{generated_fine['fine_id']}/pay", headers=auth(tokens, "librarian")
    )
    assert second.status_code == 409, f"期望 409，实际 {second.status_code}: {second.text}"

    again = client.get(
        f"{API}/fines", params={"status": "PAID"}, headers=auth(tokens, "librarian")
    )
    assert again.status_code == 200
    assert any(row["paid_at"] == first_paid_at for row in again.json()["items"])


# ---------------------------------------------------------------------------
# TC-070 读者数据越权
# ---------------------------------------------------------------------------
def test_tc070_reader_cannot_read_others(client, tokens, session, reader_id):
    """TC-070 读者查询他人罚款/借阅 → 403（BR-016 数据归属）。"""
    _make_title(session, title_id=806)
    _make_item(session, item_id=806, barcode="B9006", title_id=806)
    session.add(
        ReaderORM(
            id=990,
            reader_no="9999001",
            name="他人",
            reader_category="UNDERGRADUATE",
            registered_at=date(2026, 1, 1),
        )
    )
    session.commit()

    fines = client.get(f"{API}/fines", params={"reader_id": 990}, headers=auth(tokens, "reader"))
    assert fines.status_code == 403

    loans = client.get(f"{API}/loans", params={"reader_id": 990}, headers=auth(tokens, "reader"))
    assert loans.status_code == 403


# ---------------------------------------------------------------------------
# TC-076 / TC-080 统计对账
# ---------------------------------------------------------------------------
def test_tc076_stats_overview_matches_sql(client, tokens, session, overdue_loan):
    """TC-076/TC-080 总览指标与直连 SQL 的结果一致（不只看接口自洽）。"""
    resp = client.get(f"{API}/stats/overview", headers=auth(tokens, "librarian"))
    assert resp.status_code == 200
    body = resp.json()

    db_readers = session.execute(text("SELECT COUNT(*) FROM readers WHERE deleted = 0")).scalar()
    db_items = session.execute(
        text("SELECT COUNT(*) FROM library_items WHERE deleted = 0")
    ).scalar()
    db_active = session.execute(
        text("SELECT COUNT(*) FROM loans WHERE status = 'ACTIVE'")
    ).scalar()

    def pick(*names):
        for n in names:
            if n in body:
                return body[n]
        raise AssertionError(f"响应缺少字段，实有键：{sorted(body)}")

    assert pick("reader_count", "readers", "total_readers") == db_readers
    assert pick("item_count", "items", "total_items") == db_items
    assert pick("active_loan_count", "active_loans", "borrowing") == db_active


# ---------------------------------------------------------------------------
# TC-081 / TC-083 导入
# ---------------------------------------------------------------------------
def test_tc081_import_template(client, tokens):
    """TC-081 模板下载返回 CSV 文本，含表头。"""
    resp = client.get(
        f"{API}/admin/import/template",
        params={"target": "readers"},
        headers=auth(tokens, "admin"),
    )
    assert resp.status_code == 200
    text_body = resp.text
    assert "," in text_body
    assert "reader_no" in text_body or "学号" in text_body


def test_tc083_import_reports_bad_rows(client, tokens, session):
    """TC-083 含非法行的导入必须给出逐行错误，且不静默吞掉。"""
    csv_body = (
        "reader_no,name,reader_category,contact\n"
        "IMP0001,导入读者一,UNDERGRAUATE,13800001111\n"  # 分类非法
        "IMP0002,导入读者二,UNDERGRADUATE,13800002222\n"
    )
    resp = client.post(
        f"{API}/admin/import/readers",
        params={"filename": "e_acceptance.csv"},
        content=csv_body.encode("utf-8"),
        headers={**auth(tokens, "admin"), "Content-Type": "text/csv"},
    )
    assert resp.status_code in {200, 400}, resp.text
    body = resp.json()

    def pick(*names, default=None):
        for n in names:
            if n in body:
                return body[n]
        return default

    failed = pick("failed_rows", "failed", "error_count")
    errors = pick("errors", "error_report", "rows")
    assert failed is not None or errors is not None, f"导入报告缺少失败信息：{sorted(body)}"
    if failed is not None:
        assert failed >= 1
    if errors:
        assert len(errors) >= 1

    # 合法行是否入库取决于整批/逐行策略（Q2 待 B 确认），此处只断言「非法行没有变成合法读者」
    bad = session.execute(
        text("SELECT COUNT(*) FROM readers WHERE reader_no = 'IMP0001' AND reader_category <> 'UNDERGRADUATE'")
    ).scalar()
    assert bad == 0
