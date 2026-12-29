"""Landing events and shoe geometry for the released five-person departure."""

import json
import os
from pathlib import Path
import unittest

import numpy as np
from stride_rhythm import M, PLAYERS, edge_difference, report


class Landing(unittest.TestCase):
    def test_detect_front_and_back_as_separate_regions(self):
        y = np.linspace(-0.16, 0.08, 52)
        points = np.column_stack([np.zeros(len(y)), y, np.zeros(len(y))])
        rotations = np.array([np.eye(3), np.diag([-1, -1, 1])], dtype=float)
        np.testing.assert_array_equal(edge_difference(rotations, points), [0, 0])
        points[y < -0.09, 2] = 0.012
        points[y > 0.03, 2] = 0.004
        np.testing.assert_allclose(edge_difference(rotations, points), [8, 8])
        with self.assertRaises(ValueError):
            edge_difference(rotations, np.zeros_like(points))

    def test_count_only_full_windows(self):
        data = json.loads((M / "stride-rhythm.json").read_bytes())
        source = json.loads((M / "stride-30a.json").read_bytes())["production"]["checks"]["group"][
            "actors"
        ]
        self.assertEqual(set(PLAYERS), set(data["cast"]))
        all_rows = []
        for key, actor in data["cast"].items():
            self.assertEqual(actor["sha256"], source[key]["pose"])
            self.assertEqual([x["frame"] for x in actor["landings"]], source[key]["landings"])
            all_rows += actor["landings"]
        full = [e for e in all_rows if e["next_four_drop_mm"] is not None]
        self.assertEqual((len(all_rows), len(full)), (29, 26))
        self.assertEqual(data["complete_landings"], len(full))
        self.assertEqual(sum(e["next_four_drop_mm"] == 0 for e in full), data["no_extra_drop"])
        self.assertEqual(
            sum(e["next_four_flex_deg"] < 1 for e in full), data["less_than_one_degree"]
        )
        self.assertEqual((data["no_extra_drop"], data["less_than_one_degree"]), (25, 25))
        f = data["cast"]["Lead"]["landings"][2]
        self.assertEqual((f["frame"], f["foot"], f["local_low_offset"]), (37, ".L", -1))

    @unittest.skipUnless(
        os.getenv("KANPAI_STRIDE_30A") and os.getenv("KANPAI_TAKE"),
        "Set KANPAI_STRIDE_30A and KANPAI_TAKE to remeasure the bakes",
    )
    def test_same_load_on_all_five_rigs(self):
        root = Path(os.environ["KANPAI_TAKE"])
        self.assertEqual(
            report(Path(os.environ["KANPAI_STRIDE_30A"]), root / "soles.npz"),
            json.loads((M / "stride-rhythm.json").read_bytes()),
        )


if __name__ == "__main__":
    unittest.main()
