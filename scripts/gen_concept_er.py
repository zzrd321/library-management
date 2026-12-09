"""生成概念结构设计用的 E-R 图（Chen 记号）。

只依赖 matplotlib，不连数据库；实体/联系/基数与 `db/mysql/01_schema.sql` 一致。

输出：
    docs/db/ER-concept.png

用法（项目根目录）：
    .venv\\Scripts\\python.exe scripts/gen_concept_er.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon  # noqa: E402
import numpy as np  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

OUT = Path(__file__).resolve().parents[1].parent / "docs" / "db" / "ER-concept.png"

CENTER = (9.0, 5.9)
RX, RY = 5.6, 3.2

# 实体：角度（度）、显示名、主要属性（第一个为业务主码）
ENTITIES = [
    (135, "读者", ["学号", "姓名", "读者分类"]),
    (175, "借阅证", ["证号", "证状态"]),
    (215, "罚款记录", ["逾期天数", "金额", "缴费状态"]),
    (270, "借阅记录", ["借出日期", "应还日期", "借阅状态"]),
    (325, "馆藏副本", ["条码", "副本状态", "馆藏位置"]),
    (0, "图书标题", ["书名", "ISBN", "载体类型"]),
    (45, "预约记录", ["预约时间", "预约状态", "保留截止"]),
]

# 联系：(实体A, A端基数, 实体B, B端基数, 联系名, 菱形在线段上的位置比例, 纵向微调)
# 说明：读者—罚款的「归属」联系在图中省略（罚款经借阅记录间接归属读者），
#       完整联系清单见文档 1.3 节表格，避免主图连线穿越借阅证区域。
RELATIONS = [
    ("读者", "1", "借阅证", "1", "持有", 0.5, 0.0),
    ("读者", "1", "借阅记录", "N", "借出", 0.5, 0.0),
    ("借阅记录", "1", "罚款记录", "0..1", "产生", 0.42, 0.0),
    ("馆藏副本", "1", "借阅记录", "N", "对应", 0.58, 0.0),
    ("图书标题", "1", "馆藏副本", "N", "拥有", 0.5, 0.0),
    ("图书标题", "1", "预约记录", "N", "指向", 0.5, 0.0),
    ("读者", "1", "预约记录", "N", "预约", 0.5, 0.0),
]

ENTITY_COLOR = "#2f6f9f"
REL_COLOR = "#b5651d"
ATTR_COLOR = "#2e8b57"


def entity_pos(angle_deg: float) -> tuple[float, float]:
    rad = np.deg2rad(angle_deg)
    return (CENTER[0] + RX * np.cos(rad), CENTER[1] + RY * np.sin(rad))


def draw_diamond(ax, cx, cy, label, w=1.2, h=0.44):
    pts = [(cx, cy + h), (cx + w, cy), (cx, cy - h), (cx - w, cy)]
    ax.add_patch(
        Polygon(
            pts,
            closed=True,
            facecolor="#fff3e0",
            edgecolor=REL_COLOR,
            linewidth=1.1,
            zorder=3,
        )
    )
    ax.text(
        cx,
        cy,
        label,
        ha="center",
        va="center",
        fontsize=10.5,
        color="#7a3c0a",
        fontweight="bold",
        zorder=4,
    )


def draw_entity(ax, x, y, name):
    w, h = 2.25, 0.86
    ax.add_patch(
        FancyBboxPatch(
            (x - w / 2, y - h / 2),
            w,
            h,
            boxstyle="round,pad=0.02,rounding_size=0.10",
            facecolor="#eaf2f8",
            edgecolor=ENTITY_COLOR,
            linewidth=1.5,
            zorder=5,
        )
    )
    ax.text(
        x,
        y,
        name,
        ha="center",
        va="center",
        fontsize=13,
        color="#173b55",
        fontweight="bold",
        zorder=6,
    )


def draw_attributes(ax, x, y, attrs):
    """属性椭圆沿「圆心 → 实体」方向向外扇形排列。"""
    dx, dy = x - CENTER[0], y - CENTER[1]
    norm = np.hypot(dx, dy) or 1.0
    ux, uy = dx / norm, dy / norm
    px, py = -uy, ux  # 垂直方向
    n = len(attrs)
    for index, attr in enumerate(attrs):
        offset = (index - (n - 1) / 2) * 1.05
        ex = x + ux * 2.05 + px * offset
        ey = y + uy * 2.05 + py * offset
        # 连接线（实体边缘 → 属性）
        ax.plot(
            [x + ux * 1.12, ex - ux * 0.55],
            [y + uy * 0.44, ey - uy * 0.25],
            color=ATTR_COLOR,
            linewidth=0.8,
            zorder=1,
        )
        ax.add_patch(
            Ellipse(
                (ex, ey),
                1.45,
                0.55,
                facecolor="#f4fbf6",
                edgecolor=ATTR_COLOR,
                linewidth=0.9,
                zorder=2,
            )
        )
        ax.text(
            ex,
            ey,
            attr,
            ha="center",
            va="center",
            fontsize=8.6,
            color="#1d5b35",
            zorder=3,
        )


def main() -> None:
    fig, ax = plt.subplots(figsize=(17.6, 11.6), dpi=200)
    ax.set_xlim(0, 18)
    ax.set_ylim(-1.0, 11.3)
    ax.set_aspect("equal")
    ax.axis("off")

    pos = {name: entity_pos(angle) for angle, name, _ in ENTITIES}

    # 先画联系线和菱形，再画实体与属性，避免线盖住框
    for name_a, card_a, name_b, card_b, label, ratio, dy in RELATIONS:
        ax_a, ay_a = pos[name_a]
        ax_b, ay_b = pos[name_b]
        ax.plot([ax_a, ax_b], [ay_a, ay_b], color="#9aa5ad", linewidth=1.0, zorder=0.5)
        mx = ax_a + (ax_b - ax_a) * ratio
        my = ay_a + (ay_b - ay_a) * ratio + dy
        draw_diamond(ax, mx, my, label)

        # 基数标签：放在距端点 28% 处，沿法向偏移
        dx, dy_line = ax_b - ax_a, ay_b - ay_a
        length = np.hypot(dx, dy_line) or 1
        nx, ny = -dy_line / length, dx / length
        for ratio, card, sign in ((0.30, card_a, 1), (0.72, card_b, -1)):
            lx = ax_a + dx * ratio + nx * 0.45 * sign
            ly = ay_a + dy_line * ratio + ny * 0.45 * sign
            ax.text(
                lx,
                ly,
                card,
                ha="center",
                va="center",
                fontsize=10.5,
                color="#444444",
                fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.92),
                zorder=7,
            )

    for angle, name, attrs in ENTITIES:
        x, y = pos[name]
        draw_attributes(ax, x, y, attrs)

    for angle, name, _ in ENTITIES:
        x, y = pos[name]
        draw_entity(ax, x, y, name)

    ax.set_title(
        "图书管理系统核心业务 E-R 图（Chen 记号 · 7 个实体 · 7 个联系）",
        fontsize=17,
        fontweight="bold",
        pad=12,
    )
    ax.text(
        0.2,
        -0.72,
        "说明：矩形=实体，菱形=联系，椭圆=属性，连线旁 1/N/0..1 为基数。\n"
        "      属性仅列主要项，完整字段见第 2 章；账号（馆员/系统管理员）与规则表为支撑实体，见 1.3 节。",
        fontsize=8.8,
        color="#555555",
        linespacing=1.6,
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"written {OUT}")


if __name__ == "__main__":
    main()

