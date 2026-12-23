"""Streamlit dashboard for the REES46 cosmetics-shop analysis.

Run from the project root:
    .venv\\Scripts\\python.exe -m streamlit run src/app.py

The app only reads the small, committed dashboard_data/*.parquet and
reports/metrics.json files, so it does not need the 2.4 GB of raw CSVs.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src.config import DASHBOARD_DATA_DIR, REPORTS_DIR

st.set_page_config(
    page_title="REES46 美妆电商用户行为分析",
    page_icon="🧴",
    layout="wide",
    initial_sidebar_state="expanded",
)

INK = "#17242D"
MUTED = "#726B60"
GRID = "#E4DAC8"
BLUE = "#163A4C"
TEAL = "#2B8A7E"
GOLD = "#D4A04A"
CORAL = "#D5684B"
SLATE = "#94A3B8"
PAPER = "#F5F0E6"
CARD = "#FBF7EF"
FONT = "Noto Sans SC, Microsoft YaHei, PingFang SC, sans-serif"
TITLE_FONT = "Noto Serif SC, STZhongsong, Georgia, serif"

st.markdown(
    """
    <style>
    :root {
      --paper: #F5F0E6;
      --card: #FBF7EF;
      --ink: #17242D;
      --muted: #726B60;
      --line: #D8CEBC;
      --teal: #2B8A7E;
    }
    .stApp { background: var(--paper); color: var(--ink); }
    [data-testid="stHeader"] { background: rgba(245,240,230,0.86); }
    .block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1320px; }
    .hero {
      background: linear-gradient(135deg, #FCF8F0 0%, #F1E7D7 100%);
      border: 1px solid #DED3C1; border-radius: 20px;
      padding: 1.15rem 1.5rem 1.2rem; margin-bottom: 1.25rem;
      box-shadow: 0 10px 26px rgba(23,36,45,0.055);
    }
    .hero-top { display: flex; justify-content: space-between; gap: 1rem; align-items: center; margin-bottom: .35rem; }
    .hero .kicker { font-family: Bahnschrift, "Segoe UI", sans-serif; font-size: .76rem; letter-spacing: .1em; color: #2B8A7E; }
    .hero .code { font-family: Bahnschrift, "Segoe UI", sans-serif; font-size: .72rem; color: #8A8072; white-space: nowrap; }
    .hero h1 {
      font-family: "Noto Serif SC", STZhongsong, Georgia, serif; font-weight: 600;
      font-size: clamp(1.9rem, 3vw, 2.6rem); line-height: 1.2; color: #17242D;
      margin: 0 0 .4rem 0; padding: 0; letter-spacing: 0;
    }
    .hero p { color: #726B60; font-size: .93rem; margin: 0; line-height: 1.55; max-width: 960px; }
    h2, h3, h4 { font-family: "Noto Serif SC", STZhongsong, Georgia, serif; color: #17242D; letter-spacing: 0; }
    [data-testid="stMetric"] {
      background: var(--card); border: 1px solid #DED3C1 !important; border-radius: 16px !important;
      padding: 1rem 1.05rem .9rem !important; box-shadow: 0 5px 16px rgba(23,36,45,0.04);
    }
    [data-testid="stMetricLabel"] { color: #726B60; font-size: .81rem; }
    [data-testid="stMetricValue"] { font-family: "Noto Serif SC", Georgia, serif; color: #17242D; font-size: 1.8rem; }
    [data-testid="stSidebar"] { background: #EFE7D9; border-right: 1px solid #DED3C1; }
    .side-brand { padding: .45rem .15rem .65rem; }
    .side-kicker { font-family: Bahnschrift, "Segoe UI", sans-serif; font-size: .70rem; letter-spacing: .1em; color: #2B8A7E; margin-bottom: .35rem; }
    .side-title { font-family: "Noto Serif SC", STZhongsong, Georgia, serif; font-size: 1.65rem; font-weight: 600; color: #17242D; line-height: 1.28; }
    .side-sub { color: #726B60; font-size: .8rem; margin-top: .35rem; }
    .stTabs [data-baseweb="tab-list"] { gap: .3rem; border-bottom: 1px solid #DED3C1; }
    .stTabs [data-baseweb="tab"] { color: #726B60; padding: .45rem .9rem; }
    .stTabs [aria-selected="true"] { color: #17242D !important; font-weight: 600; }
    [data-testid="stCaptionContainer"] { color: #7C7467; }
    [data-testid="stDataFrame"] { border: 1px solid #DED3C1; border-radius: 14px; overflow: hidden; }
    [data-testid="stExpander"] { border-color: #DED3C1; border-radius: 14px; background: rgba(251,247,239,.55); }
    [data-testid="stAlert"] { border-radius: 14px; }
    </style>
    """,
    unsafe_allow_html=True,
)

EVENT_LABELS = {
    "view": "浏览",
    "cart": "加购",
    "remove_from_cart": "移出购物车",
    "purchase": "购买",
}
WEEKDAYS = {1: "周一", 2: "周二", 3: "周三", 4: "周四", 5: "周五", 6: "周六", 7: "周日"}

DATA_FILES = [
    "overview_monthly", "overview_daily", "event_mix", "funnel_overall",
    "funnel_monthly", "purchase_session_composition", "cohort_retention",
    "orders_per_buyer", "behavior_segments", "rfm_segments", "brand_revenue",
    "price_bands", "order_time_heatmap", "orders_by_hour", "orders_by_weekday",
    "repurchase_timing",
]


@st.cache_data(show_spinner=False)
def load_data() -> dict[str, pd.DataFrame]:
    return {
        name: pd.read_parquet(DASHBOARD_DATA_DIR / f"{name}.parquet")
        for name in DATA_FILES
    }


@st.cache_data(show_spinner=False)
def load_metrics() -> dict:
    return json.loads((REPORTS_DIR / "metrics.json").read_text(encoding="utf-8"))


DATA = load_data()
M = load_metrics()


def styled(fig: go.Figure, height: int = 380, legend: bool = True) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=12, r=12, t=62, b=18),
        font=dict(family=FONT, color=INK, size=13),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(251,247,239,0.42)",
        title=dict(x=0, xanchor="left", font=dict(family=TITLE_FONT, size=19, color=INK)),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
            font=dict(family=FONT, color=MUTED, size=12),
        ),
        showlegend=legend,
        hoverlabel=dict(font_family=FONT, bgcolor=CARD),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont=dict(color=MUTED))
    return fig


def page_header(
    title: str,
    subtitle: str,
    kicker: str = "REES46 / DATA BRIEF",
    code: str = "",
) -> None:
    st.markdown(
        f"""
        <div class="hero">
          <div class="hero-top"><span class="kicker">{kicker}</span><span class="code">{code}</span></div>
          <h1>{title}</h1>
          <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def overview() -> None:
    page_header(
        "美妆电商用户行为分析",
        "REES46 化妆品店 · 2019-10-01 至 2020-02-29（UTC）· 去重后 1,958 万条行为事件 · 约 164 万用户",
        "REES46  /  USER BEHAVIOUR BRIEF",
        "FIG. 00 · 2019.10 — 2020.02",
    )
    st.markdown("##### 用 5 个月的真实行为数据，回答两个问题：**用户在哪一步流失？谁值得被留下？**")

    row1 = st.columns(4)
    row1[0].metric("成交额（原始价格单位）", "634.5 万", border=True)
    row1[1].metric("购买用户", f"{M['buyers']:,}", border=True)
    row1[2].metric("订单数（购买会话）", f"{M['orders']:,}", border=True)
    row1[3].metric("客单价", f"{M['aov']:.2f}", border=True)

    row2 = st.columns(4)
    row2[0].metric("活跃用户", f"{M['users']:,}", border=True)
    row2[1].metric("事件数（去重后）", "1,958.4 万", border=True)
    row2[2].metric("复购用户占比", f"{M['repeat_buyer_pct']:.2f}%", border=True)
    row2[3].metric("复购用户成交额占比", f"{M['repeat_buyer_rev_pct']:.2f}%", border=True)
    st.caption(
        "价格单位以数据集原始字段为准（页面未标注币种）；订单 = 一个发生过购买的 user_session；"
        "复购 = 窗口内下过 ≥2 个购买会话。"
    )

    left, right = st.columns([1.65, 1.0])
    monthly = DATA["overview_monthly"]
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(
        x=monthly["month"], y=monthly["revenue"], name="成交额", marker_color=BLUE,
        text=[f"{value / 10000:.1f} 万" for value in monthly["revenue"]],
        textposition="outside", cliponaxis=False,
        hovertemplate="%{x}<br>成交额 %{y:,.0f}<extra></extra>",
    )
    fig.add_scatter(
        x=monthly["month"], y=monthly["orders"], name="订单数", mode="lines+markers",
        line=dict(color=GOLD, width=3), marker=dict(size=8),
        hovertemplate="%{x}<br>订单 %{y:,.0f}<extra></extra>",
    )
    fig.update_layout(title="月度成交额与订单数", hovermode="x unified")
    fig.update_yaxes(title_text="成交额", secondary_y=False)
    fig.update_yaxes(title_text="订单数", secondary_y=True, showgrid=False)
    left.plotly_chart(styled(fig, height=380), width="stretch", theme=None)

    mix = DATA["event_mix"].copy()
    mix["label"] = mix["event_type"].map(EVENT_LABELS)
    fig = px.pie(
        mix, names="label", values="events", hole=0.58, color="label",
        color_discrete_sequence=[BLUE, TEAL, "#CDBDA4", GOLD],
    )
    fig.update_traces(
        textinfo="label+percent", textfont=dict(size=13, color="white"),
        hovertemplate="%{label}<br>事件数 %{value:,.0f}<extra></extra>",
    )
    fig.update_layout(title="事件类型构成")
    right.plotly_chart(styled(fig, height=380, legend=False), width="stretch", theme=None)

    daily = DATA["overview_daily"].copy()
    daily["date"] = pd.to_datetime(daily["date"])
    daily["revenue_7d"] = daily["revenue"].rolling(7, min_periods=1).mean()
    top_days = daily.nlargest(2, "revenue")
    fig = go.Figure()
    fig.add_scatter(
        x=daily["date"], y=daily["revenue"], name="日成交额", mode="lines",
        line=dict(color="#D8CEBC", width=1.2),
        hovertemplate="%{x|%Y-%m-%d}<br>成交额 %{y:,.0f}<extra></extra>",
    )
    fig.add_scatter(
        x=daily["date"], y=daily["revenue_7d"], name="7 日移动平均", mode="lines",
        line=dict(color=TEAL, width=3),
        hovertemplate="%{x|%Y-%m-%d}<br>7 日均值 %{y:,.0f}<extra></extra>",
    )
    fig.add_scatter(
        x=top_days["date"], y=top_days["revenue"], mode="markers+text",
        name="成交额 Top 2 日", showlegend=False,
        marker=dict(color=CORAL, size=10),
        text=[f"{value / 10000:.2f} 万" for value in top_days["revenue"]],
        textposition="top center",
        hovertemplate="%{x|%Y-%m-%d}<br>成交额 %{y:,.0f}<extra></extra>",
    )
    fig.update_layout(title="日成交额走势：11 月下旬和 1 月末各有一次明显高峰", hovermode="x unified")
    fig.update_yaxes(title_text="成交额")
    st.plotly_chart(styled(fig, height=340), width="stretch", theme=None)

    left, right = st.columns([1.55, 1.0])
    heat = DATA["order_time_heatmap"].copy()
    heat["y"] = 7 - heat["dow"]
    heat["weekday"] = heat["dow"].map(WEEKDAYS)
    heat["hour_label"] = heat["hour"].map(lambda hour: f"{int(hour):02d}:00")
    top_weekday = DATA["orders_by_weekday"].sort_values("orders", ascending=False).iloc[0]
    top_hour = DATA["orders_by_hour"].sort_values("orders", ascending=False).iloc[0]
    max_orders = float(heat["orders"].max())
    order_bins = [500, 900, 1200, 1400, 1550]
    bin_colors = ["#DDCBAD", "#BBD2C7", "#86BDB1", "#4F9D91", "#1E7276", "#123849"]
    bin_labels = ["≤500", "501–900", "901–1,200", "1,201–1,400", "1,401–1,550", ">1,550"]
    heat["bin"] = pd.cut(
        heat["orders"], bins=[-0.1, *order_bins, float("inf")], labels=False,
    ).astype(int)
    discrete_scale = []
    for index, color in enumerate(bin_colors):
        discrete_scale.extend([[index / 6, color], [(index + 1) / 6, color]])
    marker_sizes = 6 + 26 * heat["orders"] / max_orders
    fig = go.Figure(
        go.Scatter(
            x=heat["hour"], y=heat["y"], mode="markers",
            marker=dict(
                size=marker_sizes, color=heat["bin"], colorscale=discrete_scale,
                cmin=-0.5, cmax=5.5, showscale=True,
                colorbar=dict(
                    title="订单数", thickness=12, tickvals=list(range(6)),
                    ticktext=bin_labels, outlinewidth=0, tickfont=dict(size=11),
                ),
                line=dict(width=0.8, color="white"), opacity=0.97,
            ),
            customdata=heat[["weekday", "hour_label", "orders", "revenue"]].values,
            hovertemplate="%{customdata[0]} %{customdata[1]}（UTC）<br>订单 %{customdata[2]:,.0f}<br>成交额 %{customdata[3]:,.0f}<extra></extra>",
        )
    )
    fig.add_vrect(x0=8.5, x1=13.5, fillcolor=GOLD, opacity=0.07, line_width=0, layer="below")
    fig.add_vrect(x0=17.5, x1=19.5, fillcolor=GOLD, opacity=0.045, line_width=0, layer="below")
    fig.update_layout(
        title=f"订单 Punch Card：{top_weekday['weekday']}与 UTC {int(top_hour['hour']):02d} 时最忙"
    )
    fig.update_xaxes(
        title="小时（UTC）", tickmode="array",
        tickvals=list(range(0, 24, 2)), ticktext=[f"{hour:02d}" for hour in range(0, 24, 2)],
    )
    fig.update_yaxes(
        tickmode="array", tickvals=[6, 5, 4, 3, 2, 1, 0],
        ticktext=[WEEKDAYS[dow] for dow in range(1, 8)], range=[-0.6, 6.6],
    )
    left.plotly_chart(styled(fig, height=380, legend=False), width="stretch", theme=None)
    left.caption(
        "圆越大、颜色越深 = 订单越多；订单数分为六档（≤500、501–900、901–1,200、1,201–1,400、1,401–1,550、>1,550），阈值见图例。"
        "淡金色背景为午间（09–13 时）与晚间（18–19 时）高峰带；下单时间取购买会话首次发生时间（UTC）。"
    )

    with right:
        st.markdown("#### 先看三个信号")
        st.markdown(
            f"- **漏斗在加购后断裂**：浏览会话的加购率 **{M['funnel_ordered']['view_to_cart_pct']:.2f}%**，"
            f"加购后仅 **{M['funnel_ordered']['cart_to_purchase_pct']:.2f}%** 在同会话购买；"
            f"**{M['cart_abandon']['pct']:.1f}%** 的加购会话没有成交。\n"
            f"- **复购决定收入**：复购用户只有 **{M['repeat_buyers']:,}** 人（买家的 {M['repeat_buyer_pct']:.2f}%），"
            f"却贡献 **{M['repeat_buyer_rev_pct']:.2f}%** 的成交额；但 30 日复购率仅 **{M['repeat_30d']['pct']:.2f}%**。\n"
            f"- **高消费 ≠ 高忠诚**：{M['behavior_segments']['一次性购买用户'] / M['users'] * 100:.1f}% 的用户只买过一次；"
            f"“重要发展客户” {M['rfm_segment_buyers']['重要发展客户']:,} 人贡献了 35.95% 成交额，平均却只有 1.27 单。"
        )
        st.info("下一步最值得做的是“首单后 2–4 周的第二次购买”和“加购后未购召回”，而不是只拉新。")

    st.caption(
        "数据：eCommerce Events History in Cosmetics Shop（REES46 / Open CDP，Kaggle）。"
        "本页口径为去重后的行为事件；所有金额均使用原始 price 字段，未做汇率换算。"
    )


def funnel() -> None:
    page_header(
        "转化漏斗", "会话级漏斗：从浏览到成交，流失发生在哪一步？",
        "REES46  /  CONVERSION FUNNEL", "FIG. 01",
    )
    choice = st.radio("漏斗口径", ["严格顺序（主口径）", "不限制顺序（辅助口径）"], horizontal=True)
    is_ordered = choice.startswith("严格")
    values = M["funnel_ordered"] if is_ordered else M["funnel_unordered"]
    funnel_type = "ordered" if is_ordered else "unordered"
    funnel_df = DATA["funnel_overall"].loc[lambda frame: frame["funnel_type"] == funnel_type].sort_values("sort")

    cols = st.columns(4)
    cols[0].metric("浏览会话", f"{values['view_sessions']:,}", border=True)
    cols[1].metric("浏览 → 加购", f"{values['view_to_cart_pct']:.2f}%", border=True)
    cols[2].metric("加购 → 购买", f"{values['cart_to_purchase_pct']:.2f}%", border=True)
    cols[3].metric("浏览 → 购买（整体）", f"{values['overall_pct']:.2f}%", border=True)

    tab_funnel, tab_sankey, tab_comp = st.tabs(["阶段漏斗", "流失路径 Sankey", "购买会话构成"])

    with tab_funnel:
        fig = go.Figure(
            go.Funnel(
                y=funnel_df["stage"], x=funnel_df["sessions"],
                textinfo="value+percent previous", textposition="auto",
                marker=dict(color=[BLUE, TEAL, GOLD], line=dict(width=1, color="white")),
                connector=dict(line=dict(color="#D8CEBC", width=2)),
                textfont=dict(size=14, family=FONT), opacity=0.94,
                hovertemplate="%{y}<br>会话 %{x:,.0f}<extra></extra>",
            )
        )
        fig.update_layout(title=f"会话漏斗（{choice}）")
        st.plotly_chart(styled(fig, height=390, legend=False), width="stretch", theme=None)
        st.caption(
            "严格顺序：同一会话内首次加购不早于首次浏览、首次购买不早于该次加购（不要求同一商品）。"
            "不限制顺序：同一会话中出现过对应行为即可。两种口径均以“有浏览的会话”为分母，且只统计 user_session 非空的行。"
        )

    with tab_sankey:
        left_loss = values["view_sessions"] - values["view_cart"]
        mid_loss = values["view_cart"] - values["view_cart_purchase"]
        mid_label = "浏览后加购" if is_ordered else "浏览+加购"
        buy_label = "完成购买" if is_ordered else "浏览+加购+购买"
        node_labels = [
            f"浏览会话 {values['view_sessions']:,}",
            f"未加购 {left_loss:,}",
            f"{mid_label} {values['view_cart']:,}",
            f"未购买 {mid_loss:,}",
            f"{buy_label} {values['view_cart_purchase']:,}",
        ]
        fig = go.Figure(
            go.Sankey(
                arrangement="snap",
                node=dict(
                    pad=24, thickness=24, label=node_labels,
                    color=[BLUE, "#E3B5A2", TEAL, "#E3B5A2", GOLD],
                    line=dict(width=0.5, color="white"),
                ),
                link=dict(
                    source=[0, 0, 2, 2], target=[1, 2, 3, 4],
                    value=[left_loss, values["view_cart"], mid_loss, values["view_cart_purchase"]],
                    color=[
                        "rgba(213,104,75,0.32)", "rgba(43,138,126,0.45)",
                        "rgba(213,104,75,0.32)", "rgba(212,160,74,0.55)",
                    ],
                ),
                textfont=dict(family=FONT, size=13, color=INK),
            )
        )
        fig.update_layout(
            title=f"流失流向：{choice}", height=410,
            margin=dict(l=10, r=10, t=55, b=10),
            font=dict(family=FONT, size=13, color=INK),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig, width="stretch", theme=None)
        st.caption(
            "Sankey 把同一漏斗拆成“继续 / 流失”两股流。冷色为继续，暖色为未加购或未购买；节点标签含实际会话数。"
        )

    with tab_comp:
        composition = DATA["purchase_session_composition"].copy()
        fig = go.Figure(
            go.Bar(
                x=composition["purchase_sessions"], y=composition["path"], orientation="h",
                marker_color=[BLUE, TEAL, GOLD, "#D8CEBC"],
                text=[f"{value:,}（{pct:.1f}%）" for value, pct in zip(composition["purchase_sessions"], composition["pct"])],
                textposition="outside", cliponaxis=False,
                hovertemplate="%{y}<br>购买会话 %{x:,.0f}<extra></extra>",
            )
        )
        fig.update_layout(title="购买会话里出现过哪些行为（不限制先后顺序）", xaxis_title="购买会话数")
        fig.update_yaxes(autorange="reversed")
        fig.update_xaxes(range=[0, composition["purchase_sessions"].max() * 1.42])
        st.plotly_chart(styled(fig, height=330, legend=False), width="stretch", theme=None)
        st.caption(
            "不限制行为先后顺序；例如“浏览 + 加购”包括购买发生在加购之前或之后的会话。"
            "它解释了为什么严序漏斗只覆盖 45.9% 的购买会话，也说明漏斗适合做流失诊断而非成交归因。"
        )

    monthly = DATA["funnel_monthly"]
    left, right = st.columns([1.55, 1.0])
    fig = go.Figure()
    for column, name, color in [
        ("step1_pct", "浏览 → 加购", TEAL),
        ("step2_pct", "加购 → 购买", GOLD),
        ("overall_pct", "浏览 → 购买（整体）", BLUE),
    ]:
        fig.add_scatter(
            x=monthly["month"], y=monthly[column], name=name, mode="lines+markers",
            line=dict(color=color, width=2.6), marker=dict(size=7),
            hovertemplate=f"%{{x}}<br>{name} %{{y:.2f}}%<extra></extra>",
        )
    fig.update_layout(title="月度转化率（严格顺序口径）", yaxis_title="转化率（%）", hovermode="x unified")
    left.plotly_chart(styled(fig, height=340), width="stretch", theme=None)

    with right:
        st.markdown("#### 加购之后，发生了什么？")
        st.markdown(
            f"- 加购会话 **{M['cart_abandon']['cart_sessions']:,}** 个，其中 "
            f"**{M['cart_abandon']['abandoned_sessions']:,}** 个（**{M['cart_abandon']['pct']:.2f}%**）没有产生购买；"
            f"未购购物车的中位金额是 **{M['cart_abandon']['median_abandoned_cart_value']:.2f}**（原始价格单位）。\n"
            f"- 用户层面，**{M['behavior_segments']['加购未购用户']:,}** 人在 5 个月内加购过、却从未购买。\n"
            f"- 全期 **{M['funnel_ordered']['purchase_sessions']:,}** 个购买会话中，只有 **{M['funnel_ordered']['view_cart_purchase']:,}** 个（45.9%）"
            "走完了严序的“浏览→加购→购买”。因此漏斗适合**定位站内流失**，不宜当作全站成交归因。"
        )
        st.warning("不要把“未购购物车金额”直接当作损失：它只是按加购时价格粗估的潜力池，且没有库存、运费和优惠券信息。")
    st.caption("以上均为会话级指标；4,085 行缺少 user_session 的记录不进入本页漏斗。")


def retention() -> None:
    page_header(
        "留存分析", "首购之后的第二次购买，是这门生意最重要的杠杆。",
        "REES46  /  RETENTION & SECOND PURCHASE", "FIG. 02–03",
    )
    cols = st.columns(4)
    cols[0].metric("复购用户占比", f"{M['repeat_buyer_pct']:.2f}%", border=True)
    cols[1].metric("复购成交额占比", f"{M['repeat_buyer_rev_pct']:.2f}%", border=True)
    cols[2].metric("30 日复购率", f"{M['repeat_30d']['pct']:.2f}%", border=True)
    cols[3].metric("第二次购买间隔（中位）", f"{M['time_to_second_purchase']['median_days']} 天", border=True)
    st.caption(
        f"复购 = 窗口内 ≥2 个购买会话（{M['repeat_buyers']:,} / {M['buyers']:,} 位买家）。"
        f"30 日复购率统计首次下单后 30 天内有再次购买的买家；仅纳入首单时间 ≤ 2020-01-30 的 {M['repeat_30d']['eligible_buyers']:,} 位买家。"
        f"第二次购买间隔仅统计有第二单的 {M['time_to_second_purchase']['buyers_with_second_order']:,} 位买家："
        f"P25={M['time_to_second_purchase']['p25_days']} 天，中位={M['time_to_second_purchase']['median_days']} 天，P75={M['time_to_second_purchase']['p75_days']} 天。"
    )

    cohort = DATA["cohort_retention"].copy()
    matrix = cohort.pivot(index="cohort", columns="month_index", values="retention_pct")
    max_k = int(cohort["month_index"].max())
    matrix = matrix.reindex(columns=range(max_k + 1))
    sizes = cohort.drop_duplicates("cohort").set_index("cohort")["cohort_size"]
    text = matrix.map(lambda value: "" if pd.isna(value) else f"{value:.1f}%")
    y_labels = [f"{month}  (n={sizes[month]:,})" for month in matrix.index]
    fig = go.Figure(
        go.Heatmap(
            z=matrix.values,
            x=[f"M{index}" for index in range(max_k + 1)],
            y=y_labels, text=text.values, texttemplate="%{text}",
            textfont=dict(size=14, color=INK),
            colorscale=[[0, "#F2E9DA"], [0.45, "#C8DBD1"], [1, "#5FA99D"]],
            zmin=0, zmax=100, xgap=3, ygap=3,
            colorbar=dict(title="留存率 %", thickness=14),
            hovertemplate="%{y}<br>%{x} 留存 %{z:.2f}%<extra></extra>",
        )
    )
    fig.update_layout(title="首购 cohort 的月度留存率：第 2 个月只剩约 6%–13%", xaxis_title="首购后第 k 个自然月")
    st.plotly_chart(styled(fig, height=420, legend=False), width="stretch", theme=None)
    st.caption(
        "留存 = 首购 cohort 中，在该自然月至少购买过一次的用户占比；M0 恒为 100%。空白格表示数据窗口尚未覆盖（不是 0）。"
        "首购仅指数据窗口内第一次购买（左删失）；10 月 cohort 可能包含老客，且各月受双十一、新年等促销节奏影响。"
    )

    left, right = st.columns([1.3, 1.0])
    timing = DATA["repurchase_timing"]
    curve = timing.loc[timing["days"] <= 90]
    fig = go.Figure(
        go.Scatter(
            x=curve["days"], y=curve["cum_pct"], mode="lines",
            name="累计二次购买占比", line=dict(color=TEAL, width=3),
            fill="tozeroy", fillcolor="rgba(43,138,126,0.15)",
            hovertemplate="首单后 %{x} 天<br>累计 %{y:.1f}%<extra></extra>",
        )
    )
    p25 = M["time_to_second_purchase"]["p25_days"]
    median = M["time_to_second_purchase"]["median_days"]
    p75 = M["time_to_second_purchase"]["p75_days"]
    for day, color, position in [(p25, TEAL, "top right"), (median, GOLD, "bottom right"), (p75, CORAL, "top right")]:
        value = float(timing.loc[timing["days"] == day, "cum_pct"].iloc[0])
        fig.add_scatter(
            x=[day], y=[value], mode="markers+text",
            marker=dict(color=color, size=10, line=dict(width=1.5, color="white")),
            text=[f"{day}天 {value:.1f}%"], textposition=position,
            textfont=dict(family=FONT, size=11, color=INK),
            showlegend=False, hoverinfo="skip",
        )
    fig.update_layout(title="第二单多久发生？累计二次购买曲线", xaxis_title="距首单天数", yaxis_title="累计占比（%）")
    fig.update_xaxes(range=[0, 90], tickmode="array", tickvals=[0, 15, 30, 45, 60, 75, 90])
    fig.update_yaxes(range=[0, 100])
    left.plotly_chart(styled(fig, height=340, legend=False), width="stretch", theme=None)
    left.caption(
        f"仅统计有第二单的 {M['repurchase_timing']['buyers_with_second_order']:,} 位买家；"
        f"30 天累计 {M['repurchase_timing']['pct_within_30d']:.1f}%，90 天累计 {M['repurchase_timing']['pct_within_90d']:.1f}%。曲线只展示 0–90 天。"
    )

    orders = DATA["orders_per_buyer"]
    bar_colors = [GOLD if bucket == "1" else "#D8CEBC" for bucket in orders["orders_bucket"]]
    one_order_pct = orders.loc[orders["orders_bucket"] == "1", "buyer_pct"].iloc[0]
    fig = go.Figure(
        go.Bar(
            x=orders["orders_bucket"], y=orders["buyer_pct"], marker_color=bar_colors,
            text=[f"{value:.2f}%" for value in orders["buyer_pct"]],
            textposition="outside", cliponaxis=False,
            hovertemplate="%{x} 单<br>买家占比 %{y:.2f}%<extra></extra>",
        )
    )
    fig.update_layout(title=f"{one_order_pct:.2f}% 的买家只下过 1 单", xaxis_title="购买会话数（单）", yaxis_title="买家占比（%）")
    fig.update_yaxes(range=[0, 100])
    right.plotly_chart(styled(fig, height=340, legend=False), width="stretch", theme=None)
    right.caption("金色为只买过 1 单的买家；8 单及以上的买家仅占 0.57%。")

    m1 = cohort.loc[cohort["month_index"] == 1, "retention_pct"]
    m2 = cohort.loc[cohort["month_index"] == 2, "retention_pct"]
    st.markdown("#### 留存的三条线索")
    st.markdown(
        f"- **首购后的第一个月最关键**：各 cohort 的 M1 留存为 **{m1.min():.1f}%–{m1.max():.1f}%**，M2 降到 **{m2.min():.1f}%–{m2.max():.1f}%**；"
        "留下来的人会继续贡献，但流失发生在首购后不久。\n"
        f"- **复购者价值极高**：{M['repeat_buyers']:,} 位复购买家（{M['repeat_buyer_pct']:.2f}% 的买家）贡献 **{M['repeat_buyer_rev_pct']:.2f}%** 的成交额；"
        "一次性买家有 87,215 人，是最大的可激活池。\n"
        f"- **触达节奏有依据**：有第二单的买家里，25% 在首单后 {p25} 天内、50% 在 {median} 天内完成第二单。"
        "可在首单后 7 / 21 / 30 天做分层触达并做 A/B 测试。"
    )
    st.info("注意：这是观察性数据，时间间隔只用于确定触达节奏的假设，不代表“发消息就一定会提高复购”。")


def segments() -> None:
    page_header(
        "用户分层", "行为分层 + RFM：把有限的运营资源放在最值得的人身上。",
        "REES46  /  CUSTOMER VALUE", "FIG. 04–05",
    )
    behavior = DATA["behavior_segments"]
    melt = behavior.melt(
        id_vars=["segment", "users"],
        value_vars=["user_pct", "rev_pct"],
        var_name="metric", value_name="pct",
    )
    melt["metric"] = melt["metric"].map({"user_pct": "用户占比", "rev_pct": "成交额占比"})
    order = ["仅浏览/未加购用户", "加购未购用户", "一次性购买用户", "复购用户（≥2单）"]
    melt["segment"] = pd.Categorical(melt["segment"], categories=order, ordered=True)
    fig = px.bar(
        melt.sort_values("segment"), y="segment", x="pct", color="metric", barmode="group",
        orientation="h", text="pct",
        color_discrete_map={"用户占比": SLATE, "成交额占比": GOLD},
        category_orders={"segment": order},
    )
    fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside", cliponaxis=False)
    fig.update_layout(title="行为分层：谁在使用产品，谁在贡献成交额？", xaxis_title="占比（%）", xaxis_range=[0, 88])
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(styled(fig, height=370), width="stretch", theme=None)
    st.caption("用户级去重；同一用户可跨月回访。复购 = 窗口内 ≥2 个购买会话；加购未购 = 有加购会话但窗口内从未购买。")

    st.markdown("### RFM：成交额高度集中在三类“重要客户”")
    rfm = DATA["rfm_segments"].copy()
    shown = (
        rfm.loc[rfm["buyers"] >= 100]
        .sort_values("rev_pct", ascending=False)
        .reset_index(drop=True)
    )
    shown["no"] = [str(index + 1) for index in range(len(shown))]
    tab_bubble, tab_treemap = st.tabs(["RFM 气泡矩阵", "成交额 Treemap"])
    with tab_bubble:
        fig = px.scatter(
            shown, x="avg_recency_days", y="avg_monetary", size="buyers", color="rev_pct",
            hover_name="segment", size_max=58,
            custom_data=["no", "buyers", "buyer_pct", "rev_pct", "avg_orders"],
            color_continuous_scale=[[0, "#F0E5D0"], [0.35, "#E2BE7A"], [0.65, "#7DB6A6"], [1, "#163A4C"]],
        )
        fig.update_traces(
            marker=dict(line=dict(width=1.5, color="white"), opacity=0.93),
            hovertemplate="%{hovertext}<br>买家 %{customdata[1]:,}（%{customdata[2]:.2f}%）<br>"
            "成交额占比 %{customdata[3]:.2f}%<br>平均购买会话 %{customdata[4]:.2f}<extra></extra>",
        )
        fig.add_vline(x=65, line_dash="dot", line_color="#C4B8A5")
        fig.add_hline(y=100, line_dash="dot", line_color="#C4B8A5")
        fig.update_layout(
            title="RFM 气泡矩阵：气泡大小 = 买家数，颜色 = 成交额占比",
            xaxis_title="平均最近购买距今天数（越左越近购买）",
            yaxis_title="平均成交额（原始单位）",
            coloraxis_colorbar=dict(title="成交额占比 %", thickness=12),
        )
        st.plotly_chart(styled(fig, height=440, legend=False), width="stretch", theme=None)
        st.caption(
            "悬浮查看分层名称与数值；" + "；".join(
                f"{row.no}. {row.segment}" for row in shown.itertuples()
            ) + "。"
        )
    with tab_treemap:
        tree = rfm.copy()
        tree["all"] = "全部成交额"
        fig = px.treemap(
            tree, path=["all", "segment"], values="revenue", color="rev_pct",
            color_continuous_scale=[[0, "#F0E5D0"], [0.35, "#E2BE7A"], [0.65, "#7DB6A6"], [1, "#163A4C"]],
        )
        fig.update_traces(
            texttemplate="%{label}<br>%{value:,.0f}",
            hovertemplate="%{label}<br>成交额 %{value:,.0f}<br>占比 %{percentRoot:.2%}<extra></extra>",
            textfont=dict(family=FONT),
            marker=dict(line=dict(width=1.5, color=PAPER)),
        )
        fig.update_layout(
            title="成交额 Treemap：矩形面积 = 成交额",
            coloraxis_colorbar=dict(title="成交额占比 %", thickness=12),
            margin=dict(l=4, r=4, t=55, b=4),
        )
        st.plotly_chart(fig, width="stretch", theme=None)
        st.caption("三类重要客户（价值 / 发展 / 挽留）合计贡献 87.4% 成交额；Treemap 强调面积集中度，气泡矩阵补充 RFM 位置。")

    no_map = dict(zip(shown["segment"], shown["no"]))
    display = pd.DataFrame(
        {
            "编号": rfm["segment"].map(no_map).fillna("—"),
            "分层": rfm["segment"],
            "买家数": rfm["buyers"].map(lambda value: f"{int(value):,}"),
            "买家占比": rfm["buyer_pct"].map(lambda value: f"{value:.2f}%"),
            "成交额（原始单位）": rfm["revenue"].map(lambda value: f"{value:,.0f}"),
            "成交额占比": rfm["rev_pct"].map(lambda value: f"{value:.2f}%"),
            "平均购买会话数": rfm["avg_orders"].map(lambda value: f"{value:.2f}"),
            "平均最近购买距今天数": rfm["avg_recency_days"].map(lambda value: f"{value:.1f}"),
            "平均成交额": rfm["avg_monetary"].map(lambda value: f"{value:.2f}"),
        }
    )
    st.dataframe(display, width="stretch", hide_index=True)
    st.caption(
        "R、M 按五分位打分（1–5，5 最好）；F 按购买会话数规则打分：1→1、2→2、3–4→3、5–9→4、≥10→5，"
        "因为 78.9% 的买家只有 1 单，直接按五分位会把相同的 F 值切到不同分数。三个分数均 ≥3 记为“高”。"
        "参考日期为数据快照 2020-02-29 23:59:59 UTC。编号对应气泡图；编号 1–6 为买家数 ≥100 的六个主要分层。"
    )
    with st.expander("查看 RFM 评分口径与分层规则", expanded=False):
        st.markdown(
            "- **R（Recency）**：距数据快照的天数，越小越好；按五分位给 5–1 分。\n"
            "- **F（Frequency）**：窗口内不同 `user_session` 的购买会话数（同一会话多个 purchase 事件视为一笔订单）。\n"
            "- **M（Monetary）**：所有 purchase 事件的 price 之和（含少量负值退货/调整；占成交额 <0.1%）。\n"
            "- 高 = 分数 ≥3。八类：重要价值（高R高F高M）、重要发展（高R低F高M）、重要保持（低R高F高M）、"
            "重要挽留（低R低F高M）、一般价值/发展/保持/挽留同理。\n"
            "- RFM 的 M 使用原始价格字段，不换算币种，也不包含运费、折扣和退款字段。"
        )

    st.markdown("### 给运营的三条建议（可拿去做 A/B 测试）")
    lookup = rfm.set_index("segment")
    cards = st.columns(3)
    with cards[0]:
        with st.container(border=True):
            st.markdown("#### ① 留住核心复购者")
            v = lookup.loc["重要价值客户"]
            st.markdown(
                f"**重要价值客户**：{int(v.buyers):,} 人（买家的 {v.buyer_pct:.2f}%），平均 {v.avg_orders:.2f} 单，"
                f"贡献 **{v.rev_pct:.2f}%** 成交额。\n\n"
                "**动作**：会员等级、积分加速、新品试用、专属客服；测量 30 日复购率与客单价。"
            )
    with cards[1]:
        with st.container(border=True):
            st.markdown("#### ② 把高消费首购客变成复购客")
            v = lookup.loc["重要发展客户"]
            st.markdown(
                f"**重要发展客户**：{int(v.buyers):,} 人（{v.buyer_pct:.2f}%），贡献 **{v.rev_pct:.2f}%** 成交额，"
                f"但平均仅 {v.avg_orders:.2f} 单、最近购买约 {v.avg_recency_days:.1f} 天前。\n\n"
                "**动作**：首单后 7 / 21 / 30 天分层触达，套装推荐、补货提醒、第二单优惠；目标是把他们推向“重要价值”。"
            )
    with cards[2]:
        with st.container(border=True):
            st.markdown("#### ③ 召回沉睡高价值客")
            v = lookup.loc["重要挽留客户"]
            st.markdown(
                f"**重要挽留客户**：{int(v.buyers):,} 人（{v.buyer_pct:.2f}%），贡献 **{v.rev_pct:.2f}%** 成交额，"
                f"平均最近购买已是 **{v.avg_recency_days:.0f} 天前**。\n\n"
                "**动作**：高价值沉睡名单、限时任选 2 件、个性化召回；同时用控制组验证增量，不把自然回访算成效果。"
            )

    st.markdown("### 品牌与价格：成交额集中在哪些品牌？")
    with st.expander("展开品牌与价格补充分析", expanded=False):
        brands = DATA["brand_revenue"].copy()
        known = brands.loc[~brands["is_missing"]].sort_values("revenue", ascending=False)
        top_known = known.head(10)
        brand_rows = [
            {"group": "Top 10 已知品牌", "label": row.brand, "revenue": float(row.revenue)}
            for row in top_known.itertuples()
        ]
        brand_rows.append(
            {"group": "其他已知品牌", "label": "其他已知品牌", "revenue": float(known.iloc[10:]["revenue"].sum())}
        )
        brand_rows.append(
            {"group": "未标注品牌", "label": "未标注品牌", "revenue": float(brands.loc[brands["is_missing"], "revenue"].sum())}
        )
        brand_tree = pd.DataFrame(brand_rows)
        fig = px.treemap(
            brand_tree, path=["group", "label"], values="revenue", color="group",
            color_discrete_map={
                "Top 10 已知品牌": BLUE, "其他已知品牌": "#C8B89E", "未标注品牌": "#E3D9C8",
            },
        )
        fig.update_traces(
            texttemplate="%{label}<br>%{percentRoot:.1%}",
            hovertemplate="%{label}<br>成交额 %{value:,.0f}<br>占全部成交额 %{percentRoot:.2%}<extra></extra>",
            textfont=dict(family=FONT),
            marker=dict(line=dict(width=2, color=PAPER)),
        )
        fig.update_layout(
            title="成交额 Treemap：Top 10 已知品牌、其他品牌与未标注品牌",
            margin=dict(l=4, r=4, t=55, b=4),
        )
        st.plotly_chart(fig, width="stretch", theme=None)
        bands = DATA["price_bands"].copy()
        bands_display = pd.DataFrame(
            {
                "价格带（原始单位）": bands["band"],
                "购买件数": bands["purchase_units"].map(lambda value: f"{int(value):,}"),
                "件数占比": bands["unit_pct"].map(lambda value: f"{value:.2f}%"),
                "成交额": bands["revenue"].map(lambda value: f"{value:,.0f}"),
                "成交额占比": bands["rev_pct"].map(lambda value: f"{value:.2f}%"),
            }
        )
        st.dataframe(bands_display, width="stretch", hide_index=True)
        st.caption(
            f"品牌字段缺失严重：约 **{M['data_quality']['null_brand_pct']:.1f}%** 的事件没有品牌，"
            f"缺失品牌贡献 **{M['brand']['missing_revenue_pct']:.1f}%** 的成交额，所以“Top 10 已知品牌”占全部成交额只有 {M['brand']['top10_known_revenue_pct']:.1f}%。"
            f"`category_code` 缺失 **{M['data_quality']['null_category_code_pct']:.2f}%** 且仅有 12 个取值，因此本项目不基于它做品类结论，改用品牌、价格带和商品 ID。"
        )


def methodology() -> None:
    page_header(
        "指标口径与数据说明", "口径决定结论；这里把每个数字的来源和局限讲清楚。",
        "REES46  /  APPENDIX", "NOTES",
    )
    quality = M["data_quality"]
    st.markdown(
        f"""
### 数据来源

- **数据集**：[eCommerce Events History in Cosmetics Shop](https://www.kaggle.com/datasets/mkechinov/ecommerce-events-history-in-cosmetics-shop)（Kaggle，Michael Kechinov / REES46 Open CDP）。
- **内容**：一家中型美妆网店 2019-10 至 2020-02 的真实用户行为事件（UTC），行为类型为 `view`、`cart`、`remove_from_cart`、`purchase`。
- **字段**：`event_time, event_type, product_id, category_id, category_code, brand, price, user_id, user_session`。
- **使用条件**：数据集页面说明可免费用于学习、公开作品等，只需注明来源页面和 [REES46 Marketing Platform](https://rees46.com)。本项目遵守该要求。
- **价格单位**：页面未标注币种，本项目所有“成交额”“客单价”均使用原始 `price` 数值，不做汇率换算或符号假设。

### 清洗决策

- 原始 **{quality['raw_rows']:,}** 行 → 清洗后 **{quality['clean_rows']:,}** 行，移除了 **{quality['duplicate_rows_removed']:,}** 行（{quality['duplicate_pct']:.2f}%）完全重复记录。
- 重复几乎全部集中在 `remove_from_cart`（{quality['duplicates_by_event_type'].get('remove_from_cart', 0):,} 行）和 `cart`（{quality['duplicates_by_event_type'].get('cart', 0):,} 行）；`purchase` 仅 {quality['duplicates_by_event_type'].get('purchase', 0):,} 行受影响。
- 同一秒、同一会话、同一商品的完全重复记录按日志重复处理：保留 `events` 原始表，另建 `events_clean` 去重表用于全部分析，确保可追溯。
- `user_session` 缺失的 **{quality['null_session_rows']:,}** 行不参与会话级漏斗；它们不包含任何 purchase 事件，用户级指标仍纳入。
- `brand` 缺失约 {quality['null_brand_pct']:.1f}%，`category_code` 缺失 {quality['null_category_code_pct']:.2f}%；后者只有 12 个取值，**不做品类分析**。
- 有 {quality['nonpositive_purchase_rows']} 行 purchase 的价格 ≤0（含负值，可能来自退货、冲销或价格调整）。成交额使用净额（含负值），不做截断。

### 关键指标定义

| 指标 | 定义 |
|---|---|
| 活跃用户 | 窗口内有任意事件的去重 `user_id` 数 |
| 购买用户 / 买家 | 窗口内至少有一次 `purchase` 的去重 `user_id` 数 |
| 订单（购买会话） | 至少包含一次 `purchase` 的去重 `user_session` 数；同一会话多个 purchase 事件算一笔订单 |
| 成交额 | `event_type = 'purchase'` 的 `price` 之和（原始单位） |
| 客单价 | 成交额 / 购买会话数 |
| 购买件数 | `purchase` 事件数（数据没有 quantity 字段，每条 purchase 视为一件） |
| 复购用户 | 窗口内购买会话数 ≥2 的买家 |
| 复购用户成交额占比 | 复购用户的成交额 / 全部买家成交额 |
| 30 日复购率 | 首单后 30 天内有再次购买的买家 / 首单时间早于 2020-01-30 的买家（确保有 30 天观察窗口） |
| 月度 cohort 留存 | 按首次购买自然月分组；M_k 留存 = cohort 中在第 k 个自然月有购买的用户 / cohort 规模 |
| 会话漏斗（严格顺序） | 同一 `user_session` 内，首次加购 ≥ 首次浏览且首次购买 ≥ 该次加购；分母为有浏览的会话 |
| 会话漏斗（不限制顺序） | 同一 `user_session` 内出现浏览、且同时出现加购、购买（不论先后） |
| 加购未购会话 | 有 cart、无 purchase 的会话 / 有 cart 的会话 |
| 行为分层 | 用户级去重：复购（≥2 个购买会话）、一次性购买、加购未购、仅浏览/未加购 |
| RFM | R 与 M 用五分位（1–5），F 用会话数规则打分；均 ≥3 记为高，分八类 |

### 已知局限

1. **时间窗口只有 5 个月**：首购可能早于窗口（左删失），越靠后的 cohort 观察期越短（右删失），因此不能直接比较不同 cohort 的长期留存高低，也不能把留存下降全部归因于运营。
2. **有季节与促销混杂**：11 月、12 月、1 月、2 月包含不同促销/节日周期；月度趋势不等于自然增长。
3. **字段限制**：没有币种、折扣、运费、退货金额、设备、渠道、曝光；无法计算净收入、毛利、ROI 或归因。`brand` 缺失 42% 左右，`category_code` 几乎不可用。
4. **事件顺序与完整性**：购买会话中只有 45.9% 走完严序三步，很多会话从加购或直接购买开始。这可能是用户行为（直接打开购物车/复购）或日志采集差异；因此漏斗只用于诊断站内流失，不能声称“所有购买都来自该漏斗”。
5. **相关性 ≠ 因果**：文中“首单后 7 / 21 / 30 天触达”“第二单优惠”等是基于观察数据的建议，必须用 A/B 测试验证增量效果。
6. **重复记录**：完全重复记录按日志重复处理并删除；这可能略微低估真实重复行为。购买事件受影响很小（原始 1.287M 中仅 905 行）。保留两种口径可复算。

### 复现

```bash
python -m venv .venv
.venv\\Scripts\\python -m pip install -r requirements.txt
.venv\\Scripts\\python -m src.build_database
.venv\\Scripts\\python -m src.analyze
.venv\\Scripts\\python -m src.make_figures
.venv\\Scripts\\python -m streamlit run src/app.py
```

数据下载与解压见 `scripts/download_dataset.py`、`scripts/extract_dataset.py`；原始数据和 DuckDB 文件不提交到 Git，聚合后的 `dashboard_data/*.parquet` 与 `reports/metrics.json` 会提交。
"""
    )


with st.sidebar:
    st.markdown(
        """
        <div class="side-brand">
          <div class="side-kicker">REES46 / DATA BRIEF</div>
          <div class="side-title">美妆电商<br>用户行为洞察</div>
          <div class="side-sub">漏斗 · 留存 · 分层运营</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    page = st.radio(
        "页面导航",
        ["总览", "转化漏斗", "留存分析", "用户分层", "指标口径"],
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown(
        f"**数据窗口**  \n2019-10-01 — 2020-02-29 (UTC)\n\n"
        f"**去重事件**  \n{M['data_quality']['clean_rows']:,}\n\n"
        f"**用户**  \n{M['users']:,}\n\n"
        f"**购买用户**  \n{M['buyers']:,}"
    )
    st.caption("数据：REES46 / Open CDP via Kaggle。仅供学习与作品展示；价格单位以原始字段为准。")

if page == "总览":
    overview()
elif page == "转化漏斗":
    funnel()
elif page == "留存分析":
    retention()
elif page == "用户分层":
    segments()
else:
    methodology()
