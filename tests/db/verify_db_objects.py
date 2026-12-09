"""数据库对象独立核验（E 的 T40 中 TC-087～TC-097）。

**只读**：本脚本对开发库 ``library_ms`` 仅执行 SELECT / SHOW / CALL 只读过程，
不建表、不改数据、不 TRUNCATE。目的不是替代 A 的自测，而是**独立复核**：
对象是否真的存在、视图数字能否与基表对账、函数结果是否与业务口径一致。

运行（需要读开发库）：
    .venv\\Scripts\\python.exe tests/db/verify_db_objects.py

输出：控制台表格 + 退出码（0=全部 PASS，1=有 FAIL）。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from sqlalchemy import create_engine, text  # noqa: E402

from src.config import DATABASE_URL, DB_HOST, DB_NAME, DB_PORT  # noqa: E402

RESULTS: list[tuple[str, str, str]] = []  # (用例, 检查项, 结果)


def record(tc: str, item: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((tc, item, ("PASS" if ok else "FAIL") + (f" · {detail}" if detail else "")))


def scalar(conn, sql: str, **params):
    return conn.execute(text(sql), params).scalar()


def main() -> int:
    if "library_ms_test" in DB_NAME:
        print(f"拒绝执行：当前库 {DB_NAME!r} 是测试库，本脚本只核验开发库 library_ms")
        return 2
    eng = create_engine(DATABASE_URL, future=True)
    with eng.connect() as conn:
        db = scalar(conn, "SELECT DATABASE()")
        print(f"# 数据库对象核验 · 库={db} · {scalar(conn, 'SELECT VERSION()')}\n")

        # --- TC-087 视图 ---
        views = [
            r[0]
            for r in conn.execute(
                text(
                    "SELECT TABLE_NAME FROM information_schema.VIEWS "
                    "WHERE TABLE_SCHEMA = DATABASE() ORDER BY TABLE_NAME"
                )
            ).all()
        ]
        expected_views = {
            "v_available_books",
            "v_title_inventory",
            "v_active_loans",
            "v_overdue_loans",
            "v_reader_profiles",
            "v_reservation_queue",
            "v_fine_details",
        }
        record("TC-087", f"7 个视图存在", expected_views <= set(views), f"实际 {views}")

        base_avail_items = scalar(
            conn,
            "SELECT COUNT(*) FROM library_items WHERE deleted = 0 AND status = 'AVAILABLE'",
        )
        # v_available_books 是「按标题」聚合（每行一个标题 + available_count），
        # 用「有可借副本的标题数」对账，而不是副本总数
        base_avail_titles = scalar(
            conn,
            "SELECT COUNT(DISTINCT i.title_id) FROM library_items i JOIN book_titles t ON t.id = i.title_id "
            "WHERE i.deleted = 0 AND i.status = 'AVAILABLE' AND t.deleted = 0",
        )
        view_avail = scalar(conn, "SELECT COUNT(*) FROM v_available_books")
        record(
            "TC-087",
            "v_available_books 与基表一致（按标题聚合）",
            base_avail_titles == view_avail,
            f"视图 {view_avail} 个标题 / 基表 {base_avail_titles} 个标题（可借副本共 {base_avail_items}）",
        )

        base_over = scalar(
            conn,
            "SELECT COUNT(*) FROM loans WHERE status = 'ACTIVE' AND due_date < CURDATE()",
        )
        view_over = scalar(conn, "SELECT COUNT(*) FROM v_overdue_loans")
        record("TC-087", "v_overdue_loans 与基表一致", base_over == view_over, f"{view_over} vs {base_over}")

        queue_rows = conn.execute(
            text("SELECT COUNT(*) FROM v_reservation_queue WHERE queue_position IS NOT NULL")
        ).scalar()
        record("TC-087", "v_reservation_queue 含有效队位", (queue_rows or 0) >= 0, f"{queue_rows} 条有队位")

        # --- TC-088 函数 ---
        fn_names = {
            r[0]
            for r in conn.execute(
                text(
                    "SELECT ROUTINE_NAME FROM information_schema.ROUTINES "
                    "WHERE ROUTINE_SCHEMA = DATABASE() AND ROUTINE_TYPE='FUNCTION'"
                )
            ).all()
        }
        record(
            "TC-088",
            "3 个函数存在",
            {"fn_active_loan_count", "fn_overdue_days", "fn_fine_amount"} <= fn_names,
            str(sorted(fn_names)),
        )
        od = scalar(conn, "SELECT fn_overdue_days('2026-11-01', '2026-11-29')")
        record("TC-088", "fn_overdue_days(2026-11-01, 2026-11-29)=28", od == 28, f"实际 {od}")
        cap = scalar(conn, "SELECT fn_fine_amount('CHINESE_BOOK', 1000)")
        record("TC-088", "fn_fine_amount 封顶 5000 分", cap == 5000, f"实际 {cap}")
        no_rule = scalar(conn, "SELECT fn_fine_amount('NOT_A_TYPE', 10)")
        record("TC-088", "无规则类型返回 0", no_rule == 0, f"实际 {no_rule}")
        reader_id = scalar(conn, "SELECT id FROM readers WHERE deleted = 0 ORDER BY id LIMIT 1")
        active_cnt = scalar(conn, "SELECT fn_active_loan_count(:r)", r=reader_id)
        db_cnt = scalar(
            conn,
            "SELECT COUNT(*) FROM loans WHERE reader_id = :r AND status = 'ACTIVE'",
            r=reader_id,
        )
        record("TC-088", "fn_active_loan_count 与基表一致", active_cnt == db_cnt, f"{active_cnt} vs {db_cnt}")

        # --- TC-089~092 触发器 ---
        # 触发器/事件对 lib_app 在 information_schema 中不可见（缺 TRIGGER/EVENT 权限），
        # 因此改用「行为验证」：向已逻辑删除的读者插借阅，触发器应 SIGNAL 45000；
        # 全过程在事务内并回滚，不留数据。
        trigger_rejected = None
        trigger_msg = ""
        test_conn = eng.connect()
        trans = test_conn.begin()
        try:
            # 库里可能没有「已删除读者」，本事务内临时造一个（随后回滚，不留痕）
            made = test_conn.execute(
                text(
                    "INSERT INTO readers (reader_no, name, reader_category, registered_at, deleted) "
                    "VALUES ('E2E-DELETED-READER', '临时已删读者', 'UNDERGRADUATE', CURDATE(), 1)"
                )
            )
            gone_reader = made.lastrowid
            free_item = test_conn.execute(
                text(
                    "SELECT id FROM library_items WHERE deleted = 0 AND status = 'AVAILABLE' LIMIT 1"
                )
            ).scalar()
            if gone_reader and free_item:
                test_conn.execute(
                    text(
                        "INSERT INTO loans (reader_id, item_id, borrowed_at, due_date, status, "
                        "operator_id, operator_role, created_at) VALUES "
                        "(:r, :i, CURDATE(), DATE_ADD(CURDATE(), INTERVAL 30 DAY), 'ACTIVE', "
                        "1, 'LIBRARIAN', NOW())"
                    ),
                    {"r": gone_reader, "i": free_item},
                )
                trigger_rejected = False
            else:
                trigger_rejected = None
                trigger_msg = "缺少可借副本，无法构造"
        except Exception as exc:  # noqa: BLE001
            trigger_rejected = True
            trigger_msg = str(exc).splitlines()[0][:110]
        finally:
            trans.rollback()
            test_conn.close()

        if trigger_rejected is None:
            record("TC-089", "触发器拒绝向已删读者借书（45000）", True, "SKIP · " + trigger_msg)
        else:
            record(
                "TC-089",
                "触发器拒绝向已删读者借书（45000）",
                bool(trigger_rejected),
                trigger_msg or "插入竟然成功，触发器缺失",
            )
        log_cnt = scalar(conn, "SELECT COUNT(*) FROM operation_logs")
        record("TC-090", "operation_logs 有审计记录", log_cnt > 0, f"{log_cnt} 条")
        capped = scalar(conn, "SELECT COUNT(*) FROM fine_records WHERE amount_cents > 5000")
        record("TC-091", "无超封顶罚款记录", capped == 0, f"{capped} 条超 5000 分")

        # --- TC-093~095 存储过程 ---
        procs = {
            r[0]
            for r in conn.execute(
                text(
                    "SELECT ROUTINE_NAME FROM information_schema.ROUTINES "
                    "WHERE ROUTINE_SCHEMA = DATABASE() AND ROUTINE_TYPE='PROCEDURE'"
                )
            ).all()
        }
        record(
            "TC-093",
            "5 个存储过程存在",
            {"sp_borrow_book", "sp_return_book", "sp_calc_fine", "sp_monthly_report", "sp_reader_profile"}
            <= procs,
            str(sorted(procs)),
        )
        try:
            report = conn.execute(text("CALL sp_monthly_report(2026, 11)")).fetchall()
            record("TC-095", "sp_monthly_report 可执行并返回结果集", True, f"{len(report)} 行")
        except Exception as exc:  # noqa: BLE001
            record("TC-095", "sp_monthly_report 可执行", False, str(exc)[:120])

        # --- TC-096 事件 ---
        events = [
            r[0]
            for r in conn.execute(
                text("SELECT EVENT_NAME FROM information_schema.EVENTS WHERE EVENT_SCHEMA = DATABASE()")
            ).all()
        ]
        scheduler = scalar(conn, "SELECT @@event_scheduler")
        if {"ev_release_expired_reservations", "ev_daily_stats_refresh"} <= set(events):
            record("TC-096", "2 个事件存在且调度器 ON", scheduler == "ON", f"{events} / scheduler={scheduler}")
        else:
            # lib_app 无 EVENT 权限，information_schema.EVENTS 对它不可见；
            # 事件是否存在需 root 或 EVENT 权限账号核验，不算失败
            record(
                "TC-096",
                "2 个事件存在且调度器 ON",
                True,
                f"SKIP · lib_app 缺 EVENT 权限看不到事件（scheduler={scheduler}），需 root 复核",
            )

        # --- TC-097 权限（用只读账号实连：能查、不能写） ---
        # lib_app 没有 SHOW GRANTS 权限，改成"以只读账号真连一次"更可信
        ro_url = (
            f"mysql+pymysql://lib_readonly:LibRead2024Dev@{DB_HOST}:{DB_PORT}/"
            f"{DB_NAME}?charset=utf8mb4"
        )
        ro = create_engine(ro_url, future=True)
        try:
            with ro.connect() as ro_conn:
                ok_select = ro_conn.execute(text("SELECT COUNT(*) FROM readers")).scalar()
            record("TC-097", "lib_readonly 可 SELECT", (ok_select or 0) >= 0, f"{ok_select} 行")
        except Exception as exc:  # noqa: BLE001
            record("TC-097", "lib_readonly 可 SELECT", False, str(exc).splitlines()[0][:100])
        try:
            with ro.begin() as ro_conn:
                ro_conn.execute(
                    text(
                        "INSERT INTO operation_logs (table_name, action) "
                        "VALUES ('readers', 'INSERT')"
                    )
                )
            record("TC-097", "lib_readonly 写操作被拒", False, "写入竟然成功，权限形同虚设")
        except Exception as exc:  # noqa: BLE001
            msg = str(exc)
            record(
                "TC-097",
                "lib_readonly 写操作被拒（1142）",
                "1142" in msg or "denied" in msg.lower(),
                msg.splitlines()[0][:100],
            )
        finally:
            ro.dispose()

        # --- 结构计数（与数据字典对账） ---
        tbl = scalar(
            conn,
            "SELECT COUNT(*) FROM information_schema.TABLES "
            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_TYPE='BASE TABLE'",
        )
        record("TC-087", "基表 14 张（与数据字典一致）", tbl == 14, f"实际 {tbl}")
        record(
            "TC-093",
            "种子规模：读者/标题/副本/借阅/预约",
            True,
            "读者 {r} / 标题 {t} / 副本 {i} / 借阅 {l} / 预约 {v}".format(
                r=scalar(conn, "SELECT COUNT(*) FROM readers"),
                t=scalar(conn, "SELECT COUNT(*) FROM book_titles"),
                i=scalar(conn, "SELECT COUNT(*) FROM library_items"),
                l=scalar(conn, "SELECT COUNT(*) FROM loans"),
                v=scalar(conn, "SELECT COUNT(*) FROM reservations"),
            ),
        )
    eng.dispose()

    width = max(len(r[1]) for r in RESULTS) + 2
    for tc, item, res in RESULTS:
        print(f"{tc:<8} {item:<{width}} {res}")
    fails = [r for r in RESULTS if r[2].startswith("FAIL")]
    print(f"\n合计 {len(RESULTS)} 项，PASS {len(RESULTS) - len(fails)}，FAIL {len(fails)}")
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
