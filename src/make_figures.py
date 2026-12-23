"""Render editorial-style static figures for the README and report.

Art direction: warm-ivory paper, deep-ink navy, muted teal/gold accents,
STZhongsong serif headlines, Noto Sans SC body copy. The charts borrow
specific visual languages from Tableau-style dashboards and GitHub projects:
tapered funnel + drop-off cards, rounded cohort heatmap, a cumulative
repurchase curve, waffle + dumbbell, RFM bubble matrix, and a day x hour
punch card (GitHub commit punchcard style).
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon

from src.config import DASHBOARD_DATA_DIR, FIGURES_DIR, REPORTS_DIR, ensure_directories


# ---------------------------------------------------------------------------
# Art direction
# ---------------------------------------------------------------------------
PAPER = "#F5F0E6"
CARD = "#FBF7EF"
INK = "#17242D"
MUTED = "#726B60"
HAIRLINE = "#D8CEBC"
NAVY = "#163A4C"
TEAL = "#2B8A7E"
GOLD = "#D4A04A"
CORAL = "#D5684B"
SAND = "#E8DCC8"
TAUPE = "#C5B49A"
SLATE = "#94A3B8"
PALE_GOLD = "#EBD8B2"

SANS = "Noto Sans SC"
SERIF = "STZhongsong"
NUM = "Georgia"
CAPS = "Bahnschrift"

def _register_fonts() -> None:
    """Register local font files when present; gracefully fall back elsewhere."""
    fonts_dir = Path("C:/Windows/Fonts")
    for name in (
        "NotoSansSC-VF.ttf", "STZHONGS.TTF", "bahnschrift.ttf",
        "georgia.ttf", "georgiab.ttf",
    ):
        path = fonts_dir / name
        if path.exists():
            try:
                font_manager.fontManager.addfont(str(path))
            except OSError:
                pass


def style() -> None:
    _register_fonts()
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Noto Sans SC", "Microsoft YaHei", "DejaVu Sans"],
            "font.serif": ["STZhongsong", "Georgia", "DejaVu Serif"],
            "axes.unicode_minus": False,
            "figure.facecolor": PAPER,
            "axes.facecolor": PAPER,
            "savefig.facecolor": PAPER,
            "axes.edgecolor": HAIRLINE,
            "axes.labelcolor": MUTED,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "text.color": INK,
            "font.size": 10.2,
        }
    )


def save(fig: plt.Figure, name: str) -> None:
    path = FIGURES_DIR / name
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor=PAPER)
    plt.close(fig)
    print(f"  wrote {path.name}")


def _fmt(value: float) -> str:
    return f"{value:,.0f}"


def header(fig: plt.Figure, kicker: str, headline: str, subtitle: str, code: str) -> None:
    fig.text(0.04, 0.962, kicker, fontfamily=CAPS, fontsize=8.4, color=TEAL, va="top")
    fig.text(0.96, 0.962, code, fontfamily=CAPS, fontsize=8.0, color=MUTED, ha="right", va="top")
    fig.text(0.04, 0.919, headline, fontfamily=SERIF, fontsize=23, color=INK, va="top")
    fig.text(0.04, 0.855, subtitle, fontfamily=SANS, fontsize=9.5, color=MUTED, va="top")


def footer(fig: plt.Figure, text: str) -> None:
    fig.add_artist(
        Line2D([0.04, 0.96], [0.062, 0.062], transform=fig.transFigure, color=HAIRLINE, lw=0.8)
    )
    fig.text(0.04, 0.034, text, fontfamily=SANS, fontsize=7.2, color=MUTED, va="bottom", linespacing=1.45)


def _card(ax, x0: float, y0: float, w: float, h: float, facecolor: str = CARD) -> None:
    ax.add_patch(
        FancyBboxPatch(
            (x0, y0), w, h,
            boxstyle="round,pad=0,rounding_size=0.016",
            linewidth=0.9, edgecolor=HAIRLINE, facecolor=facecolor, zorder=1,
        )
    )


def _gradient_polygon(ax, vertices, bottom_to_top_colors) -> None:
    polygon = Polygon(vertices, closed=True, facecolor="none", edgecolor="none")
    ax.add_patch(polygon)
    xs = [point[0] for point in vertices]
    ys = [point[1] for point in vertices]
    gradient = np.linspace(0, 1, 256).reshape(-1, 1)
    cmap = LinearSegmentedColormap.from_list("funnel_gradient", bottom_to_top_colors)
    image = ax.imshow(
        gradient, extent=[min(xs), max(xs), min(ys), max(ys)],
        origin="lower", aspect="auto", cmap=cmap, zorder=2,
    )
    image.set_clip_path(polygon)


# ---------------------------------------------------------------------------
# 01 Funnel
# ---------------------------------------------------------------------------
def make_funnel() -> None:
    m = json.loads((REPORTS_DIR / "metrics.json").read_text(encoding="utf-8"))
    view = m["funnel_ordered"]["view_sessions"]
    cart = m["funnel_ordered"]["view_cart"]
    buy = m["funnel_ordered"]["view_cart_purchase"]
    purchase_sessions = m["funnel_ordered"]["purchase_sessions"]

    fig = plt.figure(figsize=(12.2, 6.6))
    header(
        fig, "REES46  /  CONVERSION FUNNEL",
        "漏斗在加购之后断裂",
        "有浏览的会话中，只有 1.67% 完成「浏览 → 加购 → 购买」；最大流失发生在两步之间。",
        "FIG. 01 · 2019.10 — 2020.02",
    )
    ax = fig.add_axes([0.04, 0.12, 0.92, 0.68])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    cx = 0.255
    top_w = 0.42
    w_cart = top_w * np.sqrt(cart / view)
    w_buy = top_w * np.sqrt(buy / view)
    y_top, y_b1, y_b2 = 0.85, 0.55, 0.27

    _gradient_polygon(
        ax,
        [(cx - top_w / 2, y_top), (cx + top_w / 2, y_top),
         (cx + w_cart / 2, y_b1), (cx - w_cart / 2, y_b1)],
        ["#2B8A7E", "#1E5C6E", NAVY],
    )
    _gradient_polygon(
        ax,
        [(cx - w_cart / 2, y_b1), (cx + w_cart / 2, y_b1),
         (cx + w_buy / 2, y_b2), (cx - w_buy / 2, y_b2)],
        ["#D4A04A", "#6BB3A2", "#2B8A7E"],
    )
    ax.add_patch(Ellipse((cx, y_top), top_w, 0.030, facecolor="#0D2B3A", edgecolor="#2D6C79", lw=0.7, zorder=3))
    ax.add_patch(Ellipse((cx, y_b2), max(w_buy, 0.026), 0.022, facecolor=GOLD, edgecolor="#F3DDB0", lw=0.6, zorder=3))

    ax.text(cx, y_top - 0.070, "VIEW SESSIONS", ha="center", va="center", color="#B8CDD3", fontfamily=CAPS, fontsize=8.2)
    ax.text(cx, y_top - 0.118, "浏览会话", ha="center", va="center", color="#F7F1E6", fontfamily=SANS, fontsize=11.2)
    ax.text(cx, y_top - 0.200, _fmt(view), ha="center", va="center", color="white", fontfamily=NUM, fontsize=25, fontweight="bold")
    ax.text(cx, y_top - 0.312, "全部有浏览的会话 · 100%", ha="center", va="center", color="#C3D4D8", fontfamily=SANS, fontsize=8.5)

    # Right column: context card + two conversion cards.
    x0, w = 0.555, 0.415
    note_y0, note_h = 0.72, 0.115
    _card(ax, x0, note_y0, w, note_h, facecolor="#F0E6D5")
    ax.text(x0 + 0.026, note_y0 + note_h - 0.025, "全期购买会话", color=MUTED, fontfamily=SANS, fontsize=8.6, va="top")
    ax.text(x0 + w - 0.026, note_y0 + note_h - 0.022, f"{_fmt(purchase_sessions)}", color=INK, fontfamily=NUM, fontsize=17, fontweight="bold", ha="right", va="top")
    ax.text(
        x0 + 0.026, note_y0 + 0.026,
        f"仅 {buy / purchase_sessions * 100:.1f}% 的购买会话走完严格三步路径",
        color=MUTED, fontfamily=SANS, fontsize=8.4, va="bottom",
    )

    def conversion_card(y_center: float, index: str, title: str, count: int, rate: float, loss: int, rate_prev: float, accent: str) -> None:
        h = 0.175
        y0 = y_center - h / 2
        _card(ax, x0, y0, w, h)
        ax.text(x0 + 0.026, y0 + h - 0.022, f"{index}   {title}", color=accent, fontfamily=SANS, fontsize=8.8, fontweight="bold", va="top")
        ax.text(x0 + 0.026, y0 + 0.050, _fmt(count), color=INK, fontfamily=NUM, fontsize=20, fontweight="bold", va="bottom")
        ax.text(x0 + 0.149, y0 + 0.052, "会话", color=MUTED, fontfamily=SANS, fontsize=8.2, va="bottom")
        ax.text(x0 + w - 0.026, y0 + 0.068, f"{rate:.2f}%", color=accent, fontfamily=NUM, fontsize=19, fontweight="bold", ha="right", va="bottom")
        ax.text(x0 + w - 0.026, y0 + 0.043, "上一环节转化", color=MUTED, fontfamily=SANS, fontsize=7.6, ha="right", va="bottom")
        ax.text(x0 + 0.026, y0 + 0.016, f"流失 {_fmt(loss)} 会话  ·  {100 - rate:.2f}%", color=CORAL, fontfamily=SANS, fontsize=8.2, va="bottom")
        # Dotted connector from the funnel boundary to the card.
        ax.plot([cx + 0.02, x0 - 0.01], [y_center, y_center], color="#B8AD9C", lw=0.8, ls=(0, (3, 3)), zorder=0)
        ax.scatter([cx + (w_cart if index == "01" else w_buy) / 2], [y_center], s=18, color=SLATE, zorder=4)

    conversion_card(y_b1, "01", "浏览 → 加购", cart, m["funnel_ordered"]["view_to_cart_pct"], view - cart, 100.0, TEAL)
    conversion_card(y_b2, "02", "加购 → 购买", buy, m["funnel_ordered"]["cart_to_purchase_pct"], cart - buy, m["funnel_ordered"]["view_to_cart_pct"], GOLD)

    footer(
        fig,
        "口径：同一 user_session 内严格先后顺序（不要求同一商品）；漏斗宽度按 √会话数 缩放，标注为真实值。"
        "购买会话中仅 45.9% 走完严序三步，因此本漏斗用于站内流失诊断。",
    )
    save(fig, "01_funnel.png")


# ---------------------------------------------------------------------------
# 02 Cohort retention heatmap
# ---------------------------------------------------------------------------
def make_cohort_heatmap() -> None:
    retention = pd.read_parquet(DASHBOARD_DATA_DIR / "cohort_retention.parquet")
    rows = sorted(retention["cohort"].unique())
    columns = sorted(retention["month_index"].unique())
    matrix = retention.pivot(index="cohort", columns="month_index", values="retention_pct").reindex(index=rows, columns=columns)
    sizes = retention.drop_duplicates("cohort").set_index("cohort")["cohort_size"]
    cmap = LinearSegmentedColormap.from_list("cohort", ["#EFE5D5", "#C8D9CE", "#67A99D", "#277A77", NAVY])

    fig = plt.figure(figsize=(10.8, 6.3))
    header(
        fig, "REES46  /  COHORT RETENTION",
        "新客留存：首购次月，只留下一到两成",
        "按首次购买自然月分组 · 留存 = 同 cohort 用户在该自然月再次购买的比例。",
        "FIG. 02 · 2019.10 — 2020.02",
    )
    ax = fig.add_axes([0.045, 0.17, 0.655, 0.60])
    ax.set_xlim(-2.45, 4.55)
    ax.set_ylim(-0.62, 4.92)
    ax.axis("off")

    for index, month in enumerate(rows):
        y = len(rows) - 1 - index
        ax.text(-0.64, y + 0.10, month, ha="right", va="center", fontfamily=NUM, fontsize=10.0, fontweight="bold", color=INK)
        ax.text(-0.64, y - 0.15, f"{int(sizes[month]):,} 人", ha="right", va="center", fontfamily=SANS, fontsize=8.2, color=MUTED)
        for k in columns:
            value = matrix.loc[month, k]
            x = float(k)
            ax.add_patch(
                FancyBboxPatch(
                    (x - 0.43, y - 0.37), 0.86, 0.74,
                    boxstyle="round,pad=0,rounding_size=0.10",
                    facecolor="#EFE7DA", edgecolor="none", zorder=1,
                )
            )
            if pd.isna(value):
                ax.text(x, y, "—", ha="center", va="center", color="#B7AC99", fontsize=10, zorder=2)
                continue
            shade = float(np.clip((value / 100) ** 0.6, 0, 1))
            ax.add_patch(
                FancyBboxPatch(
                    (x - 0.43, y - 0.37), 0.86, 0.74,
                    boxstyle="round,pad=0,rounding_size=0.10",
                    facecolor=cmap(shade), edgecolor="none", zorder=2,
                )
            )
            text_color = "white" if value >= 35 else INK
            ax.text(x, y, f"{value:.1f}%", ha="center", va="center", fontfamily=NUM, fontsize=11.0, fontweight="bold", color=text_color, zorder=3)
    for k in columns:
        ax.text(float(k), 4.55, f"M{k}", ha="center", va="center", fontfamily=CAPS, fontsize=9.0, color=MUTED)
    ax.text(-2.32, 4.55, "首次购买月", ha="left", va="center", fontfamily=SANS, fontsize=8.4, color=MUTED)

    # Right-hand glance stats.
    m1 = retention.loc[retention["month_index"] == 1, "retention_pct"]
    m2 = retention.loc[retention["month_index"] == 2, "retention_pct"]
    rx = 0.755
    fig.text(rx, 0.775, "AT A GLANCE", fontfamily=CAPS, fontsize=8.2, color=TEAL)
    fig.text(rx, 0.715, f"{m1.min():.1f}%–{m1.max():.1f}%", fontfamily=NUM, fontsize=25, color=INK, fontweight="bold")
    fig.text(rx, 0.675, "次月留存（M1）", fontfamily=SANS, fontsize=9.0, color=MUTED)
    fig.text(rx, 0.585, f"{m2.min():.1f}%–{m2.max():.1f}%", fontfamily=NUM, fontsize=25, color=TEAL, fontweight="bold")
    fig.text(rx, 0.545, "第 2 个月留存（M2）", fontfamily=SANS, fontsize=9.0, color=MUTED)
    fig.add_artist(Line2D([rx, 0.955], [0.505, 0.505], transform=fig.transFigure, color=HAIRLINE, lw=0.8))
    fig.text(rx, 0.445, "颜色越深 = 留存越高\n空白格 = 尚未观察到，不是 0", fontfamily=SANS, fontsize=8.5, color=MUTED, linespacing=1.6)

    footer(
        fig,
        "留存 = 首购 cohort 中，在该自然月至少购买一次的用户占比；M0 恒为 100%。"
        "首购仅指窗口内第一次购买（左删失）；越晚的 cohort 观察期越短，且各月受促销节奏影响。",
    )
    save(fig, "02_retention_heatmap.png")


# ---------------------------------------------------------------------------
# 03 Repurchase timing curve
# ---------------------------------------------------------------------------
def make_repurchase_timing() -> None:
    timing = pd.read_parquet(DASHBOARD_DATA_DIR / "repurchase_timing.parquet")
    metrics = json.loads((REPORTS_DIR / "metrics.json").read_text(encoding="utf-8"))
    p25 = metrics["time_to_second_purchase"]["p25_days"]
    median = metrics["time_to_second_purchase"]["median_days"]
    p75 = metrics["time_to_second_purchase"]["p75_days"]

    fig = plt.figure(figsize=(11.4, 6.0))
    header(
        fig, "REES46  /  SECOND PURCHASE",
        "第二单，往往在首单后 22 天到来",
        "有第二单的 23,302 位买家 · 从首单到第二单的天数 · 累计占比（仅展示 0–90 天）。",
        "FIG. 03 · 2019.10 — 2020.02",
    )
    ax = fig.add_axes([0.075, 0.165, 0.62, 0.62])
    curve = timing.loc[timing["days"] <= 90].copy()
    ax.fill_between(curve["days"], 0, curve["cum_pct"], color=TEAL, alpha=0.10, zorder=1)
    ax.plot(curve["days"], curve["cum_pct"], color=NAVY, lw=2.8, zorder=3)
    ax.set_xlim(0, 90)
    ax.set_ylim(0, 100)
    ax.set_xticks([0, 15, 30, 45, 60, 75, 90])
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.grid(axis="y", color=HAIRLINE, lw=0.7)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(HAIRLINE)
    ax.spines["bottom"].set_color(HAIRLINE)
    ax.tick_params(length=0, labelsize=8.8)
    ax.set_xlabel("距首单天数", fontfamily=SANS, fontsize=9.2, color=MUTED, labelpad=8)
    ax.set_ylabel("累计二次购买占比（%）", fontfamily=SANS, fontsize=9.2, color=MUTED, labelpad=8)

    for day, color in [(p25, GOLD), (median, CORAL), (p75, TEAL)]:
        value = float(timing.loc[timing["days"] == day, "cum_pct"].iloc[0])
        ax.axvline(day, color=HAIRLINE, lw=0.7, ls=(0, (3, 3)), zorder=0)
        ax.scatter([day], [value], s=55, color=color, edgecolor=PAPER, linewidth=1.4, zorder=5)
    median_value = float(timing.loc[timing["days"] == median, "cum_pct"].iloc[0])
    ax.annotate(
        f"22 天 · {median_value:.1f}%", xy=(median, median_value), xytext=(36, 42),
        fontfamily=SANS, fontsize=9.2, color=INK, fontweight="bold",
        arrowprops=dict(arrowstyle="-", color="#A79C8B", lw=0.9, shrinkA=0, shrinkB=4),
        bbox=dict(boxstyle="round,pad=0.38", facecolor=CARD, edgecolor=HAIRLINE, lw=0.6),
        zorder=6,
    )
    ax.text(88, 8, f"90 天累计 {metrics['repurchase_timing']['pct_within_90d']:.1f}%", ha="right", va="bottom", fontfamily=SANS, fontsize=8.8, color=MUTED)

    # Right-hand metric stack.
    rx = 0.75
    fig.text(rx, 0.755, "MEDIAN", fontfamily=CAPS, fontsize=8.2, color=CORAL)
    fig.text(rx, 0.605, "22", fontfamily=NUM, fontsize=68, fontweight="bold", color=INK)
    fig.text(rx + 0.135, 0.635, "天", fontfamily=SERIF, fontsize=23, color=INK)
    fig.text(rx, 0.575, "第二单中位间隔", fontfamily=SANS, fontsize=9.2, color=MUTED)
    fig.add_artist(Line2D([rx, 0.955], [0.505, 0.505], transform=fig.transFigure, color=HAIRLINE, lw=0.8))
    stats = [
        (day, f"{float(timing.loc[timing['days'] == day, 'cum_pct'].iloc[0]):.1f}%")
        for day in (p25, 30, p75, 90)
    ]
    for index, (day, value_text) in enumerate(stats):
        y = 0.455 - index * 0.075
        fig.text(rx, y, value_text, fontfamily=NUM, fontsize=16.5, fontweight="bold", color=INK, va="center")
        fig.text(rx + 0.095, y, f"买家在 {day} 天内完成第二单", fontfamily=SANS, fontsize=8.6, color=MUTED, va="center")

    footer(
        fig,
        "累计占比 = 有第二单的买家中，第二单发生在首单后 ≤ d 天的人数 / 23,302；曲线展示 0–90 天。"
        "第二次购买为观察到的下一笔购买会话（同日第二单也计入，间隔为 0 天）；首单仅指窗口内首次购买。",
    )
    save(fig, "03_repurchase_timing.png")


# ---------------------------------------------------------------------------
# 04 Behaviour segments: waffle + dumbbell
# ---------------------------------------------------------------------------
def _waffle_counts(percentages: list[float], total: int = 200) -> list[int]:
    raw = [value / 100 * total for value in percentages]
    floors = [int(np.floor(value)) for value in raw]
    remaining = total - sum(floors)
    for index in sorted(range(len(raw)), key=lambda i: raw[i] - floors[i], reverse=True)[:remaining]:
        floors[index] += 1
    return floors


def make_behavior_segments() -> None:
    data = pd.read_parquet(DASHBOARD_DATA_DIR / "behavior_segments.parquet")
    order = ["仅浏览/未加购用户", "加购未购用户", "一次性购买用户", "复购用户（≥2单）"]
    data = data.set_index("segment").loc[order].reset_index()
    colors = ["#E3D9C8", TAUPE, GOLD, TEAL]
    counts = _waffle_counts(data["user_pct"].tolist(), total=200)

    fig = plt.figure(figsize=(12.2, 6.2))
    header(
        fig, "REES46  /  BEHAVIOUR SEGMENTS",
        "1.42% 的复购用户，贡献 48% 的成交额",
        "行为分层 · 6.74% 的用户买过单 · 左图每一点 ≈ 0.5% 的用户。",
        "FIG. 04 · 2019.10 — 2020.02",
    )

    ax = fig.add_axes([0.045, 0.20, 0.52, 0.585])
    ax.set_xlim(-0.65, 19.65)
    ax.set_ylim(-0.65, 9.75)
    ax.set_aspect("equal")
    ax.axis("off")
    labels = sum([[name] * count for name, count in zip(order, counts)], [])
    xs, ys, cs = [], [], []
    for index, label in enumerate(labels):
        row, col = divmod(index, 20)
        xs.append(col)
        ys.append(9 - row)
        cs.append(colors[order.index(label)])
    ax.scatter(xs, ys, s=150, c=cs, edgecolors="none", zorder=2)
    ax.annotate(
        "买过单的用户 6.74%", xy=(18.55, 0.0), xytext=(10.2, 2.15),
        fontfamily=SANS, fontsize=9.0, color=INK, fontweight="bold",
        arrowprops=dict(arrowstyle="-", color="#9B8E7D", lw=0.9, shrinkA=3, shrinkB=6),
        bbox=dict(boxstyle="round,pad=0.45", facecolor=CARD, edgecolor=HAIRLINE, lw=0.7),
        zorder=6,
    )
    handles = [Line2D([0], [0], marker="o", color="none", markerfacecolor=color, markeredgecolor="none", markersize=8) for color in colors]
    legend_labels = [
        f"仅浏览/未加购  {data['user_pct'].iloc[0]:.2f}%",
        f"加购未购  {data['user_pct'].iloc[1]:.2f}%",
        f"一次性购买  {data['user_pct'].iloc[2]:.2f}%",
        f"复购（≥2单）  {data['user_pct'].iloc[3]:.2f}%",
    ]
    fig.legend(
        handles, legend_labels, loc="lower left", bbox_to_anchor=(0.045, 0.105),
        ncol=2, frameon=False, prop=dict(family=SANS, size=8.2),
        handletextpad=0.45, columnspacing=1.8, labelspacing=0.65,
    )

    # Right: dumbbell, user share -> revenue share, within buyers.
    rx0, ry0, rw, rh = 0.665, 0.19, 0.285, 0.57
    ax2 = fig.add_axes([rx0, ry0, rw, rh])
    buyers = data.iloc[2:].reset_index(drop=True)
    buyer_colors = [GOLD, TEAL]
    y_positions = [1.0, 0.0]
    for i, row in buyers.iterrows():
        y = y_positions[i]
        user_pct = float(row["user_pct"])
        rev_pct = float(row["rev_pct"])
        color = buyer_colors[i]
        ax2.plot([user_pct, rev_pct], [y, y], color=HAIRLINE, lw=3.2, solid_capstyle="round", zorder=1)
        ax2.scatter([user_pct], [y], s=120, facecolor=CARD, edgecolor="#9B8E7D", linewidth=1.8, zorder=3)
        ax2.scatter([rev_pct], [y], s=150, color=color, edgecolor=CARD, linewidth=1.5, zorder=4)
        ax2.text(user_pct, y + 0.20, f"用户 {user_pct:.2f}%", ha="center", va="bottom", fontfamily=SANS, fontsize=8.2, color=MUTED)
        ax2.text(rev_pct + 2.6, y, f"{rev_pct:.2f}%", ha="left", va="center", fontfamily=NUM, fontsize=15.5, fontweight="bold", color=color)
        ax2.text((user_pct + rev_pct) / 2, y + 0.20, f"×{rev_pct / user_pct:.1f}", ha="center", va="bottom", fontfamily=NUM, fontsize=10.5, fontweight="bold", color=color)
    ax2.set_yticks([1, 0], ["一次性购买\n" + f"{int(buyers['users'].iloc[0]):,} 人", "复购（≥2单）\n" + f"{int(buyers['users'].iloc[1]):,} 人"])
    ax2.set_xlim(-5, 68)
    ax2.set_ylim(-0.45, 1.6)
    ax2.set_xticks([0, 10, 20, 30, 40, 50, 60])
    ax2.grid(axis="x", color=HAIRLINE, lw=0.6)
    ax2.set_axisbelow(True)
    ax2.tick_params(axis="x", length=0, labelsize=8.2)
    ax2.tick_params(axis="y", length=0, pad=10, labelsize=9.2)
    for side in ("top", "right", "left"):
        ax2.spines[side].set_visible(False)
    ax2.spines["bottom"].set_color(HAIRLINE)
    fig.text(rx0, 0.79, "买家内部：用户占比 vs 成交额占比", fontfamily=SERIF, fontsize=13.5, color=INK)
    fig.text(rx0, 0.755, "空心圆 = 用户占比   ·   实心圆 = 成交额占比", fontfamily=SANS, fontsize=8.2, color=MUTED)
    one_time_arpu = float(buyers.loc[buyers["segment"] == "一次性购买用户", "revenue"].iloc[0]) / int(buyers.loc[buyers["segment"] == "一次性购买用户", "users"].iloc[0])
    repeat_arpu = float(buyers.loc[buyers["segment"] == "复购用户（≥2单）", "revenue"].iloc[0]) / int(buyers.loc[buyers["segment"] == "复购用户（≥2单）", "users"].iloc[0])
    fig.text(rx0, 0.14, f"复购买家人均成交额 {repeat_arpu:,.1f}，是一次性买家的 {repeat_arpu / one_time_arpu:.2f} 倍", fontfamily=SANS, fontsize=8.8, color=INK)

    footer(
        fig,
        "用户级去重；复购 = 窗口内 ≥2 个购买会话；加购未购 = 有加购会话但窗口内从未购买。"
        "Waffle 用最大余数法取整到 200 点（每点 0.5%）；一次性买家 87,215 人贡献 51.95% 成交额。",
    )
    save(fig, "04_behavior_segments.png")


# ---------------------------------------------------------------------------
# 05 RFM bubble matrix
# ---------------------------------------------------------------------------
def make_rfm() -> None:
    data = pd.read_parquet(DASHBOARD_DATA_DIR / "rfm_segments.parquet")
    shown = (
        data.loc[data["buyers"] >= 100]
        .sort_values("rev_pct", ascending=False)
        .reset_index(drop=True)
    )
    fig = plt.figure(figsize=(11.8, 7.2))
    header(
        fig, "REES46  /  RFM MATRIX",
        "谁值得被留下？",
        "气泡越大 = 买家越多 · 颜色越深 = 成交额占比越高 · 横轴越左越近购买，纵轴越高客均成交额越高。",
        "FIG. 05 · 2019.10 — 2020.02",
    )
    ax = fig.add_axes([0.075, 0.255, 0.72, 0.55])
    cmap = LinearSegmentedColormap.from_list("rfm", ["#F0E5D0", "#E2BE7A", "#7DB6A6", "#2B8A7E", NAVY])
    norm = plt.Normalize(vmin=0, vmax=max(shown["rev_pct"].max(), 1))
    size_max = shown["buyers"].max()
    sizes = 70 + 2300 * (shown["buyers"] / size_max) ** 0.85
    sc = ax.scatter(
        shown["avg_recency_days"], shown["avg_monetary"],
        s=sizes, c=shown["rev_pct"], cmap=cmap, norm=norm,
        alpha=0.95, edgecolors="white", linewidths=2.0, zorder=3,
    )
    ax.axvline(65, color="#C4B8A5", lw=0.9, ls=(0, (4, 4)), zorder=1)
    ax.axhline(100, color="#C4B8A5", lw=0.9, ls=(0, (4, 4)), zorder=1)
    ax.text(2, 226, "近期 · 高客单", fontfamily=SANS, fontsize=8.8, color=MUTED, fontweight="bold")
    ax.text(131, 226, "沉睡 · 高客单", fontfamily=SANS, fontsize=8.8, color=MUTED, fontweight="bold", ha="right")
    for index, row in shown.iterrows():
        text_color = "white" if row["rev_pct"] >= 10 else INK
        ax.text(
            row["avg_recency_days"], row["avg_monetary"], str(index + 1),
            ha="center", va="center", fontfamily=NUM, fontsize=11.5 if row["buyers"] >= 5000 else 9.5,
            fontweight="bold", color=text_color, zorder=6,
        )
    ax.set_xlim(0, 135)
    ax.set_ylim(0, 240)
    ax.set_xlabel("平均最近购买距今天数", fontfamily=SANS, fontsize=9.2, color=MUTED, labelpad=8)
    ax.set_ylabel("平均成交额（原始单位）", fontfamily=SANS, fontsize=9.2, color=MUTED, labelpad=8)
    ax.grid(axis="both", color=HAIRLINE, lw=0.6, alpha=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(HAIRLINE)
    ax.spines["bottom"].set_color(HAIRLINE)
    ax.tick_params(length=0, labelsize=8.8)

    cbar = fig.colorbar(sc, ax=ax, fraction=0.035, pad=0.03, aspect=20)
    cbar.outline.set_visible(False)
    cbar.ax.tick_params(labelsize=8.0, length=0)
    cbar.set_label("成交额占比（%）", fontfamily=SANS, fontsize=8.6, color=MUTED, labelpad=8)

    # Legend in two tidy columns below the chart.
    for index, row in shown.iterrows():
        column, row_in_column = divmod(index, 3)
        x = 0.075 + column * 0.47
        y = 0.185 - row_in_column * 0.028
        fig.text(x, y, f"{index + 1}", fontfamily=NUM, fontsize=10.5, fontweight="bold", color=NAVY, va="center")
        fig.text(
            x + 0.024, y,
            f"{row['segment']}   {row['buyer_pct']:.2f}% 买家  ·  {row['rev_pct']:.2f}% 成交额",
            fontfamily=SANS, fontsize=8.9, color=INK, va="center",
        )

    footer(
        fig,
        "R、M 按五分位打分（5 最好），F 按购买会话数规则打分（1→1、2→2、3–4→3、5–9→4、≥10→5）；三项均 ≥3 记为“高”。"
        "图中展示 6 个主要分层，另 2 个极小分层共 60 人未画出；三类重要客户合计 59.1% 买家、87.4% 成交额。",
    )
    save(fig, "05_rfm_segments.png")


# ---------------------------------------------------------------------------
# 06 Order punch card
# ---------------------------------------------------------------------------
def make_punchcard() -> None:
    heat = pd.read_parquet(DASHBOARD_DATA_DIR / "order_time_heatmap.parquet")
    weekday_names = {1: "周一", 2: "周二", 3: "周三", 4: "周四", 5: "周五", 6: "周六", 7: "周日"}
    pivot = heat.pivot(index="dow", columns="hour", values="orders").reindex(index=range(1, 8), columns=range(24)).fillna(0)

    # Six explicit order ranges make the weekday/hour pattern much easier to
    # read than a continuous multi-hue gradient. Dots also grow with orders,
    # so dark + large = clearly busy.
    thresholds = [500, 900, 1200, 1400, 1550]
    bin_labels = ["≤ 500", "501–900", "901–1,200", "1,201–1,400", "1,401–1,550", "> 1,550"]
    bin_colors = ["#DDCBAD", "#BBD2C7", "#86BDB1", "#4F9D91", "#1E7276", "#123849"]
    values = pivot.values
    bin_index = np.searchsorted(thresholds, values, side="left")
    flat_bins = bin_index.ravel()

    fig = plt.figure(figsize=(12.0, 5.75))
    header(
        fig, "REES46  /  ORDER RHYTHM",
        "一周之中，周四与 UTC 午间最忙",
        f"全期 {int(pivot.values.sum()):,} 笔订单 · 圆越大、颜色越深 = 订单越多 · 六档阈值见右侧图例。",
        "FIG. 06 · 2019.10 — 2020.02",
    )
    ax = fig.add_axes([0.068, 0.165, 0.76, 0.61])
    y_positions = {dow: 7 - dow for dow in range(1, 8)}
    max_orders = pivot.values.max()
    sizes = 26 + 500 * (pivot.values / max_orders)
    x = np.repeat(np.arange(24), 7)
    y = np.tile([y_positions[dow] for dow in range(1, 8)], 24)
    # Faint warm bands behind the lunch and early-evening peaks.
    ax.axvspan(8.5, 13.5, color=GOLD, alpha=0.07, zorder=0)
    ax.axvspan(17.5, 19.5, color=GOLD, alpha=0.045, zorder=0)
    ax.scatter(
        x, y, s=sizes.ravel(), c=[bin_colors[index] for index in flat_bins],
        edgecolors=PAPER, linewidths=0.8, alpha=0.98, zorder=3,
    )
    for hour in range(0, 24, 2):
        ax.axvline(hour, color=HAIRLINE, lw=0.5, zorder=0)
    for dow in range(1, 8):
        ax.axhline(y_positions[dow], color=HAIRLINE, lw=0.5, zorder=0)
    ax.set_xlim(-0.6, 23.6)
    ax.set_ylim(-0.55, 6.75)
    ax.set_xticks(range(0, 24, 2), [f"{hour:02d}" for hour in range(0, 24, 2)])
    ax.set_yticks([y_positions[dow] for dow in range(1, 8)], [weekday_names[dow] for dow in range(1, 8)])
    ax.set_xlabel("小时（UTC）", fontfamily=SANS, fontsize=9.2, color=MUTED, labelpad=8)
    ax.tick_params(length=0, labelsize=8.8)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)

    # Discrete legend as its own small panel (replaces the old continuous bar).
    leg_ax = fig.add_axes([0.862, 0.30, 0.125, 0.48])
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")
    leg_ax.text(0.0, 1.0, "订单数（单）", fontfamily=SANS, fontsize=8.2, color=MUTED, va="top")
    legend_y = np.linspace(0.82, 0.24, 6)
    leg_ax.scatter([0.085] * 6, legend_y, s=100, c=bin_colors, edgecolors=PAPER, linewidths=0.8, zorder=2)
    for y_value, label in zip(legend_y, bin_labels):
        leg_ax.text(0.235, y_value, label, va="center", fontfamily=NUM, fontsize=8.8, color=INK)
    leg_ax.text(0.0, 0.035, "圆越大 · 颜色越深\n= 订单越多", fontfamily=SANS, fontsize=7.4, color=MUTED, va="bottom", linespacing=1.5)

    flat = pivot.stack()
    (top_dow, top_hour) = flat.idxmax()
    peak_orders = int(flat.max())
    ax.scatter([top_hour], [y_positions[top_dow]], s=280, facecolors="none", edgecolors=CORAL, linewidths=2.0, zorder=5)
    footer(
        fig,
        "订单按购买会话首次发生时间计（UTC）；淡金色背景标出午间（09–13 时）与晚间（18–19 时）高峰带。"
        f"周四 {int(pivot.loc[4].sum()):,} 单最高；{top_hour:02d}:00 单点峰值 {peak_orders:,} 单（红圈）。灵感：GitHub commit punchcard（Chris Parmer）。",
    )
    save(fig, "06_order_punchcard.png")


def main() -> None:
    ensure_directories()
    style()
    print("Rendering editorial figures...")
    make_funnel()
    make_cohort_heatmap()
    make_repurchase_timing()
    make_behavior_segments()
    make_rfm()
    make_punchcard()
    print("Figures done")


if __name__ == "__main__":
    main()
