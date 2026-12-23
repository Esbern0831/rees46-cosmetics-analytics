"""Compute the portfolio's aggregated metrics and dashboard data.

All business metrics use ``events_clean`` (exact duplicate event rows removed).
The output is small: dashboard_data/*.parquet + reports/metrics.json.

Usage:
    .venv\\Scripts\\python.exe -m src.analyze
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from typing import Any

import duckdb
import pandas as pd

from src.config import (
    DASHBOARD_DATA_DIR,
    DB_PATH,
    REPORTS_DIR,
    ensure_directories,
)
from src.rfm import add_segments


SNAPSHOT_SQL = "SELECT max(event_time) FROM events_clean"


def _write(df: pd.DataFrame, name: str) -> None:
    df.to_parquet(DASHBOARD_DATA_DIR / f"{name}.parquet", index=False)
    print(f"  wrote {name}.parquet ({len(df):,} rows)")


def _scalar(connection: duckdb.DuckDBPyConnection, sql: str) -> Any:
    return connection.execute(sql).fetchone()[0]


def _pct(numerator: float, denominator: float) -> float:
    return round(100.0 * numerator / denominator, 2) if denominator else 0.0


def _ordered_funnel(connection: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    row = connection.execute(
        """
        WITH s AS (
            SELECT user_session,
                min(event_time) FILTER (WHERE event_type = 'view') AS first_view,
                min(event_time) FILTER (WHERE event_type = 'cart') AS first_cart,
                min(event_time) FILTER (WHERE event_type = 'purchase') AS first_purchase
            FROM events_clean
            WHERE user_session IS NOT NULL
            GROUP BY 1
        )
        SELECT
            count(*) FILTER (WHERE first_view IS NOT NULL) AS view_sessions,
            count(*) FILTER (
                WHERE first_view IS NOT NULL AND first_cart IS NOT NULL
                  AND first_cart >= first_view
            ) AS view_cart,
            count(*) FILTER (
                WHERE first_view IS NOT NULL AND first_cart IS NOT NULL
                  AND first_cart >= first_view
                  AND first_purchase IS NOT NULL AND first_purchase >= first_cart
            ) AS view_cart_purchase,
            count(*) FILTER (WHERE first_purchase IS NOT NULL) AS purchase_sessions
        FROM s
        """
    ).fetchdf().iloc[0]
    view_sessions = int(row["view_sessions"])
    view_cart = int(row["view_cart"])
    completed = int(row["view_cart_purchase"])
    return {
        "view_sessions": view_sessions,
        "view_cart": view_cart,
        "view_cart_purchase": completed,
        "purchase_sessions": int(row["purchase_sessions"]),
        "view_to_cart_pct": _pct(view_cart, view_sessions),
        "cart_to_purchase_pct": _pct(completed, view_cart),
        "overall_pct": _pct(completed, view_sessions),
    }


def _unordered_funnel(connection: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    row = connection.execute(
        """
        WITH s AS (
            SELECT user_session,
                bool_or(event_type = 'view') AS has_view,
                bool_or(event_type = 'cart') AS has_cart,
                bool_or(event_type = 'purchase') AS has_purchase
            FROM events_clean
            WHERE user_session IS NOT NULL
            GROUP BY 1
        )
        SELECT
            count(*) FILTER (WHERE has_view) AS view_sessions,
            count(*) FILTER (WHERE has_view AND has_cart) AS view_cart,
            count(*) FILTER (WHERE has_view AND has_cart AND has_purchase) AS view_cart_purchase
        FROM s
        """
    ).fetchdf().iloc[0]
    view_sessions = int(row["view_sessions"])
    view_cart = int(row["view_cart"])
    completed = int(row["view_cart_purchase"])
    return {
        "view_sessions": view_sessions,
        "view_cart": view_cart,
        "view_cart_purchase": completed,
        "view_to_cart_pct": _pct(view_cart, view_sessions),
        "cart_to_purchase_pct": _pct(completed, view_cart),
        "overall_pct": _pct(completed, view_sessions),
    }


def _funnel_frame(funnel_type: str, values: dict[str, Any]) -> pd.DataFrame:
    stages = [
        ("浏览", values["view_sessions"]),
        ("浏览 → 加购", values["view_cart"]),
        ("浏览 → 加购 → 购买", values["view_cart_purchase"]),
    ]
    base = values["view_sessions"]
    previous = None
    rows = []
    for index, (stage, count) in enumerate(stages, start=1):
        step_pct = 100.0 if previous is None else _pct(count, previous)
        rows.append(
            {
                "funnel_type": funnel_type,
                "sort": index,
                "stage": stage,
                "sessions": int(count),
                "step_pct": round(step_pct, 2),
                "overall_pct": _pct(count, base),
            }
        )
        previous = count
    return pd.DataFrame(rows)


def main() -> None:
    started = time.perf_counter()
    ensure_directories()
    connection = duckdb.connect(str(DB_PATH), read_only=True)
    connection.execute("SET threads = 8")
    snapshot = _scalar(connection, SNAPSHOT_SQL)
    metrics: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "snapshot_timestamp_utc": str(snapshot),
        "source": {
            "name": "eCommerce Events History in Cosmetics Shop (REES46 / Open CDP)",
            "url": "https://www.kaggle.com/datasets/mkechinov/ecommerce-events-history-in-cosmetics-shop",
            "license": "Data files © Original Authors — free use with attribution per dataset page",
        },
    }

    print("1/9 Build overview tables")
    monthly = connection.execute(
        """
        WITH e AS (
            SELECT strftime(date_trunc('month', event_time), '%Y-%m') AS month,
                   count(*) AS events, count(DISTINCT user_id) AS active_users,
                   count(DISTINCT user_session) FILTER (WHERE user_session IS NOT NULL) AS sessions,
                   count(*) FILTER (WHERE event_type = 'view') AS views,
                   count(*) FILTER (WHERE event_type = 'cart') AS carts
            FROM events_clean GROUP BY 1
        ), p AS (
            SELECT strftime(date_trunc('month', event_time), '%Y-%m') AS month,
                   count(DISTINCT user_id) AS buyers,
                   count(DISTINCT user_session) AS orders,
                   count(*) AS purchase_units,
                   sum(price) AS revenue
            FROM events_clean WHERE event_type = 'purchase' GROUP BY 1
        )
        SELECT e.month, e.events, e.active_users, e.sessions, e.views, e.carts,
               p.buyers, p.orders, p.purchase_units, round(p.revenue, 2) AS revenue,
               round(p.revenue / p.orders, 2) AS aov
        FROM e JOIN p USING (month) ORDER BY e.month
        """
    ).fetchdf()
    _write(monthly, "overview_monthly")

    daily = connection.execute(
        """
        SELECT CAST(event_time AS DATE) AS date, count(*) AS events,
               count(DISTINCT user_id) AS active_users,
               count(DISTINCT user_session) FILTER (WHERE user_session IS NOT NULL) AS sessions,
               count(DISTINCT user_id) FILTER (WHERE event_type = 'purchase') AS buyers,
               count(DISTINCT user_session) FILTER (WHERE event_type = 'purchase') AS orders,
               count(*) FILTER (WHERE event_type = 'purchase') AS purchase_units,
               round(sum(price) FILTER (WHERE event_type = 'purchase'), 2) AS revenue
        FROM events_clean GROUP BY 1 ORDER BY 1
        """
    ).fetchdf()
    _write(daily, "overview_daily")

    event_mix = connection.execute(
        """
        SELECT event_type, count(*) AS events,
               round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS event_pct
        FROM events_clean GROUP BY 1 ORDER BY events DESC
        """
    ).fetchdf()
    _write(event_mix, "event_mix")

    print("2/9 Funnel tables")
    ordered = _ordered_funnel(connection)
    unordered = _unordered_funnel(connection)
    funnel_overall = pd.concat(
        [
            _funnel_frame("ordered", ordered),
            _funnel_frame("unordered", unordered),
        ],
        ignore_index=True,
    )
    _write(funnel_overall, "funnel_overall")

    funnel_monthly = connection.execute(
        """
        WITH s AS (
            SELECT user_session,
                   date_trunc('month', min(event_time)) AS session_month,
                   min(event_time) FILTER (WHERE event_type = 'view') AS first_view,
                   min(event_time) FILTER (WHERE event_type = 'cart') AS first_cart,
                   min(event_time) FILTER (WHERE event_type = 'purchase') AS first_purchase
            FROM events_clean WHERE user_session IS NOT NULL GROUP BY 1
        )
        SELECT strftime(session_month, '%Y-%m') AS month,
               count(*) FILTER (WHERE first_view IS NOT NULL) AS view_sessions,
               count(*) FILTER (
                   WHERE first_view IS NOT NULL AND first_cart IS NOT NULL
                     AND first_cart >= first_view
               ) AS view_cart,
               count(*) FILTER (
                   WHERE first_view IS NOT NULL AND first_cart IS NOT NULL
                     AND first_cart >= first_view
                     AND first_purchase IS NOT NULL AND first_purchase >= first_cart
               ) AS view_cart_purchase,
               count(*) FILTER (WHERE first_purchase IS NOT NULL) AS purchase_sessions
        FROM s GROUP BY 1 ORDER BY 1
        """
    ).fetchdf()
    funnel_monthly["step1_pct"] = (
        funnel_monthly["view_cart"] / funnel_monthly["view_sessions"] * 100
    ).round(2)
    funnel_monthly["step2_pct"] = (
        funnel_monthly["view_cart_purchase"] / funnel_monthly["view_cart"] * 100
    ).round(2)
    funnel_monthly["overall_pct"] = (
        funnel_monthly["view_cart_purchase"] / funnel_monthly["view_sessions"] * 100
    ).round(2)
    _write(funnel_monthly, "funnel_monthly")

    purchase_composition = connection.execute(
        """
        WITH s AS (
            SELECT user_session,
                   bool_or(event_type = 'view') AS has_view,
                   bool_or(event_type = 'cart') AS has_cart,
                   bool_or(event_type = 'purchase') AS has_purchase
            FROM events_clean WHERE user_session IS NOT NULL GROUP BY 1
        )
        SELECT CASE
                   WHEN has_view AND has_cart THEN '浏览 + 加购'
                   WHEN has_view AND NOT has_cart THEN '仅浏览'
                   WHEN NOT has_view AND has_cart THEN '仅加购'
                   ELSE '仅直接购买'
               END AS path,
               count(*) AS purchase_sessions
        FROM s WHERE has_purchase
        GROUP BY 1 ORDER BY purchase_sessions DESC
        """
    ).fetchdf()
    purchase_composition["pct"] = (
        purchase_composition["purchase_sessions"]
        / purchase_composition["purchase_sessions"].sum()
        * 100
    ).round(2)
    _write(purchase_composition, "purchase_session_composition")

    print("3/9 Purchase KPIs, cohorts and repeat behaviour")
    buyers_kpi = connection.execute(
        """
        WITH p AS (
            SELECT user_id, count(DISTINCT user_session) AS orders,
                   count(*) AS units, sum(price) AS revenue
            FROM events_clean WHERE event_type = 'purchase' GROUP BY 1
        )
        SELECT count(*) AS buyers, sum(orders) AS orders, sum(units) AS purchase_units,
               sum(revenue) AS revenue, avg(orders) AS avg_orders,
               count(*) FILTER (WHERE orders >= 2) AS repeat_buyers,
               sum(revenue) FILTER (WHERE orders >= 2) AS repeat_buyer_revenue
        FROM p
        """
    ).fetchdf().iloc[0]
    metrics.update(
        {
            "buyers": int(buyers_kpi.buyers),
            "orders": int(buyers_kpi.orders),
            "purchase_units": int(buyers_kpi.purchase_units),
            "revenue": round(float(buyers_kpi.revenue), 2),
            "aov": round(float(buyers_kpi.revenue) / int(buyers_kpi.orders), 2),
            "avg_units_per_order": round(
                int(buyers_kpi.purchase_units) / int(buyers_kpi.orders), 2
            ),
            "avg_unit_price": round(
                float(buyers_kpi.revenue) / int(buyers_kpi.purchase_units), 2
            ),
            "avg_orders_per_buyer": round(float(buyers_kpi.avg_orders), 2),
            "repeat_buyers": int(buyers_kpi.repeat_buyers),
            "repeat_buyer_pct": _pct(int(buyers_kpi.repeat_buyers), int(buyers_kpi.buyers)),
            "repeat_buyer_revenue": round(float(buyers_kpi.repeat_buyer_revenue), 2),
            "repeat_buyer_rev_pct": _pct(
                float(buyers_kpi.repeat_buyer_revenue), float(buyers_kpi.revenue)
            ),
        }
    )

    orders_per_buyer = connection.execute(
        """
        WITH p AS (
            SELECT user_id, count(DISTINCT user_session) AS orders
            FROM events_clean WHERE event_type = 'purchase' GROUP BY 1
        )
        SELECT CASE WHEN orders >= 8 THEN '8+' ELSE CAST(orders AS VARCHAR) END AS orders_bucket,
               count(*) AS buyers
        FROM p GROUP BY 1
        """
    ).fetchdf()
    orders_per_buyer["sort"] = orders_per_buyer["orders_bucket"].map(
        {"8+": 8, **{str(i): i for i in range(1, 8)}}
    )
    orders_per_buyer = orders_per_buyer.sort_values("sort").drop(columns="sort")
    orders_per_buyer["buyer_pct"] = (
        orders_per_buyer["buyers"] / orders_per_buyer["buyers"].sum() * 100
    ).round(2)
    _write(orders_per_buyer, "orders_per_buyer")

    repeat_30d = connection.execute(
        """
        WITH orders AS (
            SELECT user_id, user_session, min(event_time) AS order_time
            FROM events_clean WHERE event_type = 'purchase' GROUP BY 1, 2
        ), first_order AS (
            SELECT user_id, min(order_time) AS first_order FROM orders GROUP BY 1
        ), flagged AS (
            SELECT f.user_id, f.first_order,
                   max(CASE WHEN o.order_time > f.first_order
                             AND o.order_time <= f.first_order + INTERVAL 30 DAY
                            THEN 1 ELSE 0 END) AS repeat_30d
            FROM first_order f JOIN orders o USING (user_id)
            GROUP BY 1, 2
        )
        SELECT count(*) AS eligible_buyers, sum(repeat_30d) AS repeat_buyers
        FROM flagged WHERE first_order <= TIMESTAMP '2020-01-30 23:59:59'
        """
    ).fetchdf().iloc[0]
    metrics["repeat_30d"] = {
        "eligible_buyers": int(repeat_30d.eligible_buyers),
        "repeat_buyers": int(repeat_30d.repeat_buyers),
        "pct": _pct(int(repeat_30d.repeat_buyers), int(repeat_30d.eligible_buyers)),
    }

    timing = connection.execute(
        """
        WITH orders AS (
            SELECT user_id, user_session, min(event_time) AS order_time
            FROM events_clean WHERE event_type = 'purchase' GROUP BY 1, 2
        ), first_order AS (
            SELECT user_id, min(order_time) AS first_order FROM orders GROUP BY 1
        ), next_order AS (
            SELECT f.user_id, min(o.order_time) AS second_order
            FROM first_order f JOIN orders o
              ON f.user_id = o.user_id AND o.order_time > f.first_order
            GROUP BY 1
        )
        SELECT count(*) AS buyers, count(second_order) AS buyers_with_second_order,
               quantile_cont(datediff('day', f.first_order, n.second_order), 0.25) AS p25_days,
               quantile_cont(datediff('day', f.first_order, n.second_order), 0.5) AS median_days,
               quantile_cont(datediff('day', f.first_order, n.second_order), 0.75) AS p75_days
        FROM first_order f LEFT JOIN next_order n USING (user_id)
        """
    ).fetchdf().iloc[0]
    metrics["time_to_second_purchase"] = {
        "buyers_with_second_order": int(timing.buyers_with_second_order),
        "p25_days": int(timing.p25_days),
        "median_days": int(timing.median_days),
        "p75_days": int(timing.p75_days),
    }

    # Cumulative share of repeat buyers whose second order happened by day d.
    # This powers the repurchase-timing area chart next to the cohort heatmap.
    second_order_days = connection.execute(
        """
        WITH orders AS (
            SELECT user_id, user_session, min(event_time) AS order_time
            FROM events_clean WHERE event_type = 'purchase' GROUP BY 1, 2
        ), first_order AS (
            SELECT user_id, min(order_time) AS first_order FROM orders GROUP BY 1
        ), next_order AS (
            SELECT f.user_id, min(o.order_time) AS second_order
            FROM first_order f JOIN orders o
              ON f.user_id = o.user_id AND o.order_time > f.first_order
            GROUP BY 1
        )
        SELECT datediff('day', f.first_order, n.second_order) AS days
        FROM first_order f JOIN next_order n USING (user_id)
        """
    ).fetchdf()
    days_series = second_order_days["days"].astype(int).sort_values()
    timeline = pd.DataFrame({"days": range(int(days_series.max()) + 1)})
    timeline["buyers_cum"] = timeline["days"].map(
        lambda day: int((days_series <= day).sum())
    )
    timeline["cum_pct"] = (timeline["buyers_cum"] / len(days_series) * 100).round(2)
    _write(timeline, "repurchase_timing")
    metrics["repurchase_timing"] = {
        "buyers_with_second_order": int(len(days_series)),
        "days_observed_max": int(days_series.max()),
        "pct_within_7d": round(float((days_series <= 7).mean() * 100), 2),
        "pct_within_30d": round(float((days_series <= 30).mean() * 100), 2),
        "pct_within_90d": round(float((days_series <= 90).mean() * 100), 2),
    }

    cohort_long = connection.execute(
        """
        WITH first_purchase AS (
            SELECT user_id, min(event_time) AS first_purchase_time
            FROM events_clean WHERE event_type = 'purchase' GROUP BY 1
        ), active AS (
            SELECT DISTINCT user_id, date_trunc('month', event_time) AS month
            FROM events_clean WHERE event_type = 'purchase'
        )
        SELECT strftime(date_trunc('month', f.first_purchase_time), '%Y-%m') AS cohort,
               a.month::DATE AS active_month,
               count(DISTINCT f.user_id) AS retained
        FROM first_purchase f JOIN active a USING (user_id)
        GROUP BY 1, 2
        """
    ).fetchdf()
    cohort_long["active_month"] = pd.to_datetime(cohort_long["active_month"])
    cohort_sizes = connection.execute(
        """
        SELECT strftime(date_trunc('month', first_purchase_time), '%Y-%m') AS cohort,
               count(*) AS cohort_size
        FROM (
            SELECT user_id, min(event_time) AS first_purchase_time
            FROM events_clean WHERE event_type = 'purchase' GROUP BY 1
        ) GROUP BY 1 ORDER BY 1
        """
    ).fetchdf()
    last_month = pd.Period(pd.Timestamp(snapshot).strftime("%Y-%m"), freq="M")
    retention_rows = []
    for _, size_row in cohort_sizes.iterrows():
        cohort = size_row["cohort"]
        max_k = (last_month - pd.Period(cohort, freq="M")).n
        cohort_start = pd.Period(cohort, freq="M").to_timestamp().date()
        for k in range(max_k + 1):
            active_month = (pd.Period(cohort, freq="M") + k).to_timestamp().date()
            retained = int(
                cohort_long.loc[
                    (cohort_long["cohort"] == cohort)
                    & (cohort_long["active_month"].dt.date == active_month),
                    "retained",
                ].sum()
            )
            retention_rows.append(
                {
                    "cohort": cohort,
                    "cohort_size": int(size_row["cohort_size"]),
                    "month_index": k,
                    "active_month": active_month,
                    "retained": retained,
                    "retention_pct": round(retained / int(size_row["cohort_size"]) * 100, 2),
                }
            )
    cohort_retention = pd.DataFrame(retention_rows)
    _write(cohort_retention, "cohort_retention")
    metrics["cohort_sizes"] = {
        row["cohort"]: int(row["cohort_size"]) for _, row in cohort_sizes.iterrows()
    }

    print("4/9 Behaviour segments and cart abandonment")
    behavior = connection.execute(
        """
        WITH u AS (
            SELECT user_id,
                   bool_or(event_type = 'purchase') AS has_purchase,
                   bool_or(event_type = 'cart') AS has_cart,
                   count(DISTINCT CASE WHEN event_type = 'purchase' THEN user_session END) AS orders,
                   coalesce(sum(CASE WHEN event_type = 'purchase' THEN price END), 0) AS revenue
            FROM events_clean GROUP BY 1
        )
        SELECT CASE
                   WHEN has_purchase AND orders >= 2 THEN '复购用户（≥2单）'
                   WHEN has_purchase THEN '一次性购买用户'
                   WHEN has_cart THEN '加购未购用户'
                   ELSE '仅浏览/未加购用户'
               END AS segment,
               count(*) AS users, round(sum(revenue), 2) AS revenue
        FROM u GROUP BY 1
        """
    ).fetchdf()
    behavior["order"] = behavior["segment"].map(
        {"仅浏览/未加购用户": 1, "加购未购用户": 2, "一次性购买用户": 3, "复购用户（≥2单）": 4}
    )
    behavior = behavior.sort_values("order").drop(columns="order")
    total_users = int(behavior["users"].sum())
    behavior["user_pct"] = (behavior["users"] / behavior["users"].sum() * 100).round(2)
    behavior["rev_pct"] = (
        behavior["revenue"] / behavior["revenue"].sum() * 100
    ).round(2)
    behavior = behavior[
        ["segment", "users", "user_pct", "revenue", "rev_pct"]
    ]
    _write(behavior, "behavior_segments")
    metrics["users"] = total_users
    metrics["behavior_segments"] = {
        row["segment"]: int(row["users"]) for _, row in behavior.iterrows()
    }

    cart = connection.execute(
        """
        WITH s AS (
            SELECT user_session,
                   bool_or(event_type = 'cart') AS has_cart,
                   bool_or(event_type = 'purchase') AS has_purchase,
                   sum(price) FILTER (WHERE event_type = 'cart') AS cart_value
            FROM events_clean WHERE user_session IS NOT NULL GROUP BY 1
        )
        SELECT count(*) FILTER (WHERE has_cart) AS cart_sessions,
               count(*) FILTER (WHERE has_cart AND NOT has_purchase) AS abandoned_sessions,
               median(cart_value) FILTER (WHERE has_cart AND NOT has_purchase) AS median_abandoned_cart_value
        FROM s
        """
    ).fetchdf().iloc[0]
    metrics["cart_abandon"] = {
        "cart_sessions": int(cart.cart_sessions),
        "abandoned_sessions": int(cart.abandoned_sessions),
        "pct": _pct(int(cart.abandoned_sessions), int(cart.cart_sessions)),
        "median_abandoned_cart_value": round(float(cart.median_abandoned_cart_value), 2),
    }

    print("5/9 RFM segments")
    rfm = connection.execute(
        """
        WITH snap AS (SELECT max(event_time) AS snapshot FROM events_clean),
        p AS (
            SELECT user_id, max(event_time) AS last_purchase,
                   count(DISTINCT user_session) AS orders, sum(price) AS monetary
            FROM events_clean WHERE event_type = 'purchase' GROUP BY 1
        )
        SELECT p.user_id, date_diff('day', last_purchase, snap.snapshot) AS recency,
               orders, monetary,
               6 - ntile(5) OVER (
                   ORDER BY date_diff('day', last_purchase, snap.snapshot) ASC, user_id ASC
               ) AS r_score,
               CASE WHEN orders >= 10 THEN 5 WHEN orders >= 5 THEN 4
                    WHEN orders >= 3 THEN 3 WHEN orders = 2 THEN 2 ELSE 1 END AS f_score,
               ntile(5) OVER (ORDER BY monetary ASC, user_id ASC) AS m_score
        FROM p, snap
        """
    ).fetchdf()
    rfm = add_segments(rfm)
    rfm_segments = (
        rfm.groupby("segment")
        .agg(
            buyers=("user_id", "count"),
            revenue=("monetary", "sum"),
            avg_orders=("orders", "mean"),
            avg_recency_days=("recency", "mean"),
            avg_monetary=("monetary", "mean"),
        )
        .reset_index()
    )
    rfm_segments["buyer_pct"] = (
        rfm_segments["buyers"] / rfm_segments["buyers"].sum() * 100
    ).round(2)
    rfm_segments["rev_pct"] = (
        rfm_segments["revenue"] / rfm_segments["revenue"].sum() * 100
    ).round(2)
    rfm_segments = rfm_segments.sort_values("revenue", ascending=False)
    for column in ("revenue", "avg_orders", "avg_recency_days", "avg_monetary"):
        rfm_segments[column] = rfm_segments[column].round(2)
    _write(rfm_segments, "rfm_segments")
    metrics["rfm_segment_buyers"] = {
        row["segment"]: int(row["buyers"]) for _, row in rfm_segments.iterrows()
    }

    print("6/9 Brand and price analysis")
    brands = connection.execute(
        """
        SELECT coalesce(brand, '(未标注)') AS brand,
               brand IS NULL AS is_missing,
               round(sum(price) FILTER (WHERE event_type = 'purchase'), 2) AS revenue,
               count(*) FILTER (WHERE event_type = 'purchase') AS purchase_units,
               count(DISTINCT user_id) FILTER (WHERE event_type = 'purchase') AS buyers,
               round(avg(price) FILTER (WHERE event_type = 'purchase'), 2) AS avg_price
        FROM events_clean
        GROUP BY 1, 2
        HAVING revenue > 0
        ORDER BY revenue DESC
        """
    ).fetchdf()
    _write(brands, "brand_revenue")
    missing_rev = float(brands.loc[brands["is_missing"], "revenue"].sum())
    known_brands = brands.loc[~brands["is_missing"]]
    metrics["brand"] = {
        "missing_revenue_pct": _pct(missing_rev, float(brands["revenue"].sum())),
        "top10_known_revenue_pct": _pct(
            float(known_brands.head(10)["revenue"].sum()), float(brands["revenue"].sum())
        ),
        "brand_count_including_missing": int(len(brands)),
    }

    price_bands = connection.execute(
        """
        SELECT CASE
                   WHEN price < 2 THEN '1: <2'
                   WHEN price < 5 THEN '2: 2–4.99'
                   WHEN price < 10 THEN '3: 5–9.99'
                   WHEN price < 20 THEN '4: 10–19.99'
                   ELSE '5: ≥20'
               END AS band,
               count(*) AS purchase_units,
               round(sum(price), 2) AS revenue
        FROM events_clean WHERE event_type = 'purchase'
        GROUP BY 1 ORDER BY 1
        """
    ).fetchdf()
    price_bands["unit_pct"] = (
        price_bands["purchase_units"] / price_bands["purchase_units"].sum() * 100
    ).round(2)
    price_bands["rev_pct"] = (
        price_bands["revenue"] / price_bands["revenue"].sum() * 100
    ).round(2)
    _write(price_bands, "price_bands")

    print("7/9 Order-time heatmap tables")
    order_time = connection.execute(
        """
        WITH o AS (
            SELECT user_session,
                   min(event_time) FILTER (WHERE event_type = 'purchase') AS order_time,
                   sum(price) AS revenue
            FROM events_clean WHERE event_type = 'purchase' GROUP BY 1
        )
        SELECT isodow(order_time) AS dow, extract(hour FROM order_time) AS hour,
               count(*) AS orders, round(sum(revenue), 2) AS revenue
        FROM o GROUP BY 1, 2 ORDER BY 1, 2
        """
    ).fetchdf()
    _write(order_time, "order_time_heatmap")
    by_hour = (
        order_time.groupby("hour", as_index=False)
        .agg(orders=("orders", "sum"), revenue=("revenue", "sum"))
        .sort_values("orders", ascending=False)
    )
    _write(by_hour, "orders_by_hour")
    by_weekday = (
        order_time.groupby("dow", as_index=False)
        .agg(orders=("orders", "sum"), revenue=("revenue", "sum"))
        .sort_values("dow")
    )
    weekday_names = {
        1: "周一", 2: "周二", 3: "周三", 4: "周四", 5: "周五", 6: "周六", 7: "周日"
    }
    by_weekday["weekday"] = by_weekday["dow"].map(weekday_names)
    _write(by_weekday, "orders_by_weekday")

    print("8/9 Data quality")
    raw_rows = int(_scalar(connection, "SELECT count(*) FROM events"))
    clean_rows = int(_scalar(connection, "SELECT count(*) FROM events_clean"))
    null_category = connection.execute(
        "SELECT 100.0 * avg(CASE WHEN category_code IS NULL THEN 1 ELSE 0 END) FROM events_clean"
    ).fetchone()[0]
    null_brand = connection.execute(
        "SELECT 100.0 * avg(CASE WHEN brand IS NULL THEN 1 ELSE 0 END) FROM events_clean"
    ).fetchone()[0]
    nonpos_purchase = int(
        _scalar(
            connection,
            "SELECT count(*) FROM events_clean WHERE event_type = 'purchase' AND price <= 0",
        )
    )
    null_sessions = int(
        _scalar(connection, "SELECT count(*) FROM events_clean WHERE user_session IS NULL")
    )
    duplicate_by_type = connection.execute(
        """
        WITH dup AS (
            SELECT event_time, event_type, product_id, category_id, category_code,
                   brand, price, user_id, user_session, count(*) AS c
            FROM events GROUP BY ALL HAVING count(*) > 1
        )
        SELECT event_type, sum(c - 1) AS extra_rows FROM dup GROUP BY 1 ORDER BY extra_rows DESC
        """
    ).fetchdf()
    data_quality = {
        "raw_rows": raw_rows,
        "clean_rows": clean_rows,
        "duplicate_rows_removed": raw_rows - clean_rows,
        "duplicate_pct": _pct(raw_rows - clean_rows, raw_rows),
        "duplicates_by_event_type": {
            row["event_type"]: int(row["extra_rows"]) for _, row in duplicate_by_type.iterrows()
        },
        "null_brand_pct": round(float(null_brand), 2),
        "null_category_code_pct": round(float(null_category), 2),
        "nonpositive_purchase_rows": nonpos_purchase,
        "null_session_rows": null_sessions,
        "distinct_products": int(_scalar(connection, "SELECT count(DISTINCT product_id) FROM events_clean")),
        "distinct_brands": int(
            _scalar(connection, "SELECT count(DISTINCT brand) FILTER (WHERE brand IS NOT NULL) FROM events_clean")
        ),
        "distinct_sessions": int(
            _scalar(connection, "SELECT count(DISTINCT user_session) FILTER (WHERE user_session IS NOT NULL) FROM events_clean")
        ),
    }
    metrics["data_quality"] = data_quality
    metrics["funnel_ordered"] = ordered
    metrics["funnel_unordered"] = unordered
    metrics["purchase_session_composition"] = {
        row["path"]: int(row["purchase_sessions"])
        for _, row in purchase_composition.iterrows()
    }
    metrics["event_counts"] = {
        row["event_type"]: int(row["events"]) for _, row in event_mix.iterrows()
    }

    print("9/9 Write metrics.json")
    (REPORTS_DIR / "metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    connection.close()
    print(f"Done in {time.perf_counter() - started:.1f}s")
    print(json.dumps({k: metrics[k] for k in ("buyers", "orders", "revenue", "repeat_buyer_pct", "repeat_buyer_rev_pct")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
