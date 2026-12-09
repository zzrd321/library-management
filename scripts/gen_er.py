"""生成 ER 图（T43）：直接读 information_schema，保证与 01_schema.sql 一致。

输出：
    docs/db/ER.png       实体-联系总览（表 + 关键列 + 8 条外键关系）
    docs/db/ER-full.png  全属性图（14 张表全部字段，供报告附录）

用法（项目根目录）：
    .venv\\Scripts\\python.exe scripts/gen_er.py
"""

from __future__ import annotations

import os
from pathlib import Path

import matplotlib
import pymysql

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

from src.config import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER  # noqa: E402

# 中文字体：Windows 用微软雅黑/黑体，Linux/macOS 回退 Noto/文泉驿/DejaVu，
# 避免换机后表名与标题显示为方块。
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "WenQuanYi Zen Hei",
    "PingFang SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False

OUT_DIR = Path(__file__).resolve().parents[1].parent / "docs" / "db"

GROUPS = {
    "readers": "#2f6f9f",
    "borrow_cards": "#2f6f9f",
    "librarians": "#2f6f9f",
    "system_admins": "#2f6f9f",
    "book_titles": "#2e8b57",
    "library_items": "#2e8b57",
    "loans": "#b5651d",
    "reservations": "#b5651d",
    "fine_records": "#a33b3b",
    "borrow_policies": "#6a4c93",
    "fine_rules": "#6a4c93",
    "operation_logs": "#555555",
    "import_logs": "#555555",
    "daily_stats": "#555555",
}

# 四列布局（同列内自顶向下堆叠，避免框重叠）
COLUMNS = [
    ["readers", "borrow_cards", "librarians", "system_admins"],
    ["book_titles", "library_items", "loans", "reservations"],
    ["borrow_policies", "fine_rules", "fine_records"],
    ["operation_logs", "import_logs", "daily_stats"],
]

RELATIONS = [
    ("borrow_cards", "reader_id", "readers", "id", "1 : 0..1"),
    ("library_items", "title_id", "book_titles", "id", "1 : N"),
    ("loans", "reader_id", "readers", "id", "1 : N"),
    ("loans", "item_id", "library_items", "id", "1 : N"),
    ("reservations", "reader_id", "readers", "id", "1 : N"),
    ("reservations", "title_id", "book_titles", "id", "1 : N"),
    ("fine_records", "loan_id", "loans", "id", "1 : 0..1"),
    ("fine_records", "reader_id", "readers", "id", "1 : N"),
]

KEY_COLUMNS = {
    "id", "reader_id", "item_id", "title_id", "loan_id", "status",
    "card_no", "barcode", "reader_no", "staff_no", "category", "item_type",
}


def fetch_schema():
    conn = pymysql.connect(
        host=DB_HOST, port=int(DB_PORT), user=DB_USER, password=DB_PASSWORD,
        database=DB_NAME, charset="utf8mb4",
    )
    with conn.cursor(pymysql.cursors.DictCursor) as cur:
        cur.execute(
            """
            SELECT c.TABLE_NAME, c.COLUMN_NAME, c.COLUMN_TYPE, c.COLUMN_KEY, c.EXTRA
              FROM information_schema.COLUMNS c
              JOIN information_schema.TABLES t
                ON t.TABLE_SCHEMA = c.TABLE_SCHEMA AND t.TABLE_NAME = c.TABLE_NAME
             WHERE c.TABLE_SCHEMA = %s AND t.TABLE_TYPE = 'BASE TABLE'
             ORDER BY c.TABLE_NAME, c.ORDINAL_POSITION
            """,
            (DB_NAME,),
        )
        cols = cur.fetchall()
        cur.execute(
            """
            SELECT TABLE_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME
              FROM information_schema.KEY_COLUMN_USAGE
             WHERE TABLE_SCHEMA = %s AND REFERENCED_TABLE_NAME IS NOT NULL
            """,
            (DB_NAME,),
        )
        fks = cur.fetchall()
    conn.close()

    tables: dict[str, list[dict]] = {}
    for c in cols:
        tables.setdefault(c["TABLE_NAME"], []).append(c)
    fk_cols = {(f["TABLE_NAME"], f["COLUMN_NAME"]) for f in fks}
    return tables, fk_cols


def short_type(t: str) -> str:
    return {
        "int": "INT", "tinyint": "TINYINT", "varchar": "VARCHAR", "date": "DATE",
        "datetime": "DATETIME", "json": "JSON", "bigint": "BIGINT",
    }.get(t.split("(")[0], t.split("(")[0].upper())


def layout(tables, full: bool):
    """按列堆叠，返回 {table: (x, y, w, h, shown_cols)} 与画布尺寸。"""
    width = 6.6
    gap_x = 1.8
    gap_y = 1.0
    title_h = 0.44
    line_h = 0.245 if full else 0.30
    boxes = {}
    max_y = 0.0
    for col_idx, names in enumerate(COLUMNS):
        y = 1.0
        x = 0.8 + col_idx * (width + gap_x)
        for name in reversed(names):
            if name not in tables:
                continue
            columns = tables[name]
            shown = columns if full else [
                c for c in columns
                if c["COLUMN_KEY"] == "PRI"
                or (name, c["COLUMN_NAME"]) in fk_cols_global
                or c["COLUMN_NAME"] in KEY_COLUMNS
            ]
            h = title_h + line_h * len(shown) + 0.18
            boxes[name] = (x, y, width, h, shown)
            y += h + gap_y
            max_y = max(max_y, y)
    return boxes, 0.8 + len(COLUMNS) * (width + gap_x), max_y + 0.4


fk_cols_global: set[tuple[str, str]] = set()


def draw(tables, fk_cols, full: bool, path: Path):
    global fk_cols_global
    fk_cols_global = fk_cols
    boxes, max_x, max_y = layout(tables, full)

    fig_w = max(10.0, max_x * 0.42)
    fig_h = max(7.0, max_y * 0.42)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=200)
    ax.set_xlim(0, max_x)
    ax.set_ylim(0, max_y)
    ax.axis("off")

    line_h = 0.245 if full else 0.30
    title_h = 0.44

    for table, (x, y, w, h, shown) in boxes.items():
        color = GROUPS.get(table, "#444444")
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.02,rounding_size=0.08",
            linewidth=1.2, edgecolor=color, facecolor="white", zorder=2,
        ))
        ax.add_patch(FancyBboxPatch(
            (x, y + h - title_h), w, title_h,
            boxstyle="round,pad=0.02,rounding_size=0.08",
            linewidth=0, facecolor=color, zorder=3,
        ))
        ax.text(x + w / 2, y + h - title_h / 2, table, ha="center", va="center",
                color="white", fontsize=9 if full else 9.5, fontweight="bold", zorder=4)

        for idx, col in enumerate(shown):
            cy = y + h - title_h - line_h * (idx + 0.6)
            is_pk = col["COLUMN_KEY"] == "PRI"
            is_fk = (table, col["COLUMN_NAME"]) in fk_cols
            mark = "PK" if is_pk else ("FK" if is_fk else "")
            label = f"{mark} {col['COLUMN_NAME']}" if mark else f"   {col['COLUMN_NAME']}"
            ax.text(x + 0.12, cy, label, ha="left", va="center",
                    fontsize=6.4 if full else 7.2,
                    fontweight="bold" if mark else "normal", zorder=4)
            if full:
                ax.text(x + w - 0.12, cy, short_type(col["COLUMN_TYPE"]),
                        ha="right", va="center", fontsize=5.8, color="#666666", zorder=4)

    for idx, (child, col, parent, pcol, label) in enumerate(RELATIONS):
        if child not in boxes or parent not in boxes:
            continue
        cx, cy, cw, ch = boxes[child][:4]
        px, py, pw, ph = boxes[parent][:4]
        if px < cx:      # 父表在左
            start = (cx, cy + ch * 0.5)
            end = (px + pw, py + ph * 0.5)
        else:            # 父表在右
            start = (cx + cw, cy + ch * 0.5)
            end = (px, py + ph * 0.5)
        ax.annotate("", xy=end, xytext=start,
                    arrowprops=dict(arrowstyle="-|>", color="#888888", lw=1.0,
                                    shrinkA=2, shrinkB=2,
                                    connectionstyle="arc3,rad=0.05"),
                    zorder=1)
        # 标签放在靠子表 30% 处，并按序号上下错开，避免多条线标签重叠
        lx = start[0] + (end[0] - start[0]) * 0.3
        ly = start[1] + (end[1] - start[1]) * 0.3 + (0.18 if idx % 2 == 0 else -0.18)
        ax.text(lx, ly, label,
                fontsize=6.8, color="#555555", ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9),
                zorder=5)

    ax.set_title("图书管理系统 ER 图（MySQL 8.0 · 14 表 · 8 外键）",
                 fontsize=15, fontweight="bold", pad=16)
    note = ("PK 主键   FK 外键   |   依据 db/mysql/01_schema.sql 逆向生成（scripts/gen_er.py）"
            if full else
            "总览：仅列主键、外键与关键业务列；全部字段见 ER-full.png")
    ax.text(0.4, 0.18, note, fontsize=7.5, color="#555555")

    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"written {path} ({os.path.getsize(path)} bytes)")


def main() -> None:
    tables, fk_cols = fetch_schema()
    print(f"base_tables={len(tables)} fk_columns={len(fk_cols)}")
    draw(tables, fk_cols, full=False, path=OUT_DIR / "ER.png")
    draw(tables, fk_cols, full=True, path=OUT_DIR / "ER-full.png")


if __name__ == "__main__":
    main()
