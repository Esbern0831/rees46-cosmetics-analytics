"""Consistency checks for the generated metrics and dashboard aggregates."""

import json
import unittest

import pandas as pd

from src.config import DASHBOARD_DATA_DIR, REPORTS_DIR


class ArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.metrics = json.loads((REPORTS_DIR / "metrics.json").read_text(encoding="utf-8"))
        cls.behavior = pd.read_parquet(DASHBOARD_DATA_DIR / "behavior_segments.parquet")
        cls.funnel = pd.read_parquet(DASHBOARD_DATA_DIR / "funnel_overall.parquet")
        cls.retention = pd.read_parquet(DASHBOARD_DATA_DIR / "cohort_retention.parquet")
        cls.rfm = pd.read_parquet(DASHBOARD_DATA_DIR / "rfm_segments.parquet")
        cls.timing = pd.read_parquet(DASHBOARD_DATA_DIR / "repurchase_timing.parquet")

    def test_behavior_segments_partition_all_users(self) -> None:
        self.assertEqual(int(self.behavior["users"].sum()), self.metrics["users"])
        self.assertEqual(set(self.behavior["segment"]), {"仅浏览/未加购用户", "加购未购用户", "一次性购买用户", "复购用户（≥2单）"})

    def test_repeat_buyer_identity(self) -> None:
        self.assertEqual(
            self.metrics["repeat_buyers"] + int(self.behavior.loc[self.behavior["segment"] == "一次性购买用户", "users"].iloc[0]),
            self.metrics["buyers"],
        )
        revenue = self.metrics["repeat_buyer_revenue"] + float(
            self.behavior.loc[self.behavior["segment"] == "一次性购买用户", "revenue"].iloc[0]
        )
        self.assertAlmostEqual(revenue, self.metrics["revenue"], places=2)

    def test_funnel_is_monotonic(self) -> None:
        for funnel_type in ("ordered", "unordered"):
            values = self.funnel.loc[self.funnel["funnel_type"] == funnel_type, "sessions"].tolist()
            self.assertEqual(values, sorted(values, reverse=True))
            self.assertTrue(all(value > 0 for value in values))

    def test_rfm_covers_every_buyer_once(self) -> None:
        self.assertEqual(int(self.rfm["buyers"].sum()), self.metrics["buyers"])
        self.assertAlmostEqual(float(self.rfm["rev_pct"].sum()), 100.0, delta=0.05)

    def test_cohort_m0_is_full_cohort(self) -> None:
        m0 = self.retention.loc[self.retention["month_index"] == 0]
        self.assertTrue((m0["retained"] == m0["cohort_size"]).all())
        self.assertTrue((m0["retention_pct"] == 100.0).all())

    def test_repurchase_timing_curve_is_cumulative(self) -> None:
        self.assertTrue(self.timing["cum_pct"].is_monotonic_increasing)
        self.assertTrue(self.timing["cum_pct"].between(0, 100).all())
        self.assertAlmostEqual(float(self.timing["cum_pct"].iloc[-1]), 100.0, places=2)
        self.assertEqual(
            int(self.timing["buyers_cum"].iloc[-1]),
            self.metrics["repurchase_timing"]["buyers_with_second_order"],
        )


if __name__ == "__main__":
    unittest.main()
