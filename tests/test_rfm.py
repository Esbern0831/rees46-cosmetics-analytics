import unittest

import pandas as pd

from src.rfm import assign_segment


def scores(r: int, f: int, m: int) -> pd.Series:
    return pd.Series({"r_score": r, "f_score": f, "m_score": m})


class RfmSegmentTests(unittest.TestCase):
    def test_eight_classic_segments(self) -> None:
        cases = {
            (5, 5, 5): "重要价值客户",
            (2, 5, 5): "重要保持客户",
            (5, 1, 5): "重要发展客户",
            (2, 1, 5): "重要挽留客户",
            (5, 5, 1): "一般价值客户",
            (2, 5, 1): "一般保持客户",
            (5, 1, 1): "一般发展客户",
            (2, 1, 1): "一般挽留客户",
        }
        for (r, f, m), expected in cases.items():
            with self.subTest(scores=(r, f, m)):
                self.assertEqual(assign_segment(scores(r, f, m)), expected)

    def test_boundary_is_high_at_three(self) -> None:
        self.assertEqual(assign_segment(scores(3, 3, 3)), "重要价值客户")
        self.assertEqual(assign_segment(scores(3, 2, 3)), "重要发展客户")
        self.assertEqual(assign_segment(scores(2, 3, 3)), "重要保持客户")


if __name__ == "__main__":
    unittest.main()
