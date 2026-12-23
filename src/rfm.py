"""RFM scoring and eight-segment classification.

The F score is rule-based rather than quintile-based because 78.9% of buyers
placed only one order. Splitting tied F values across quintiles would assign
the same "1 order" behaviour different scores.
"""

from __future__ import annotations

import pandas as pd


SEGMENTS = [
    "重要价值客户",
    "重要发展客户",
    "重要保持客户",
    "重要挽留客户",
    "一般价值客户",
    "一般发展客户",
    "一般保持客户",
    "一般挽留客户",
]


def assign_segment(row: pd.Series) -> str:
    """Classify one buyer; scores are 1-5 and >=3 is treated as 'high'."""
    high_r = row["r_score"] >= 3
    high_f = row["f_score"] >= 3
    high_m = row["m_score"] >= 3

    if high_r and high_f and high_m:
        return "重要价值客户"
    if not high_r and high_f and high_m:
        return "重要保持客户"
    if high_r and not high_f and high_m:
        return "重要发展客户"
    if not high_r and not high_f and high_m:
        return "重要挽留客户"
    if high_r and high_f and not high_m:
        return "一般价值客户"
    if not high_r and high_f and not high_m:
        return "一般保持客户"
    if high_r and not high_f and not high_m:
        return "一般发展客户"
    return "一般挽留客户"


def add_segments(rfm: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of the scored RFM frame with a ``segment`` column."""
    missing = {"r_score", "f_score", "m_score"} - set(rfm.columns)
    if missing:
        raise ValueError(f"RFM frame is missing columns: {sorted(missing)}")
    result = rfm.copy()
    result["segment"] = result.apply(assign_segment, axis=1)
    return result
