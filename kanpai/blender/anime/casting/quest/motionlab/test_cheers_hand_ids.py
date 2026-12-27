"""The active take must keep the same physical point through subdivision and animation."""

from pathlib import Path
import unittest
import json
from hashlib import sha256

import numpy as np

from cheers_hand_ids import correspondence, error, check_receipt, TOL

HERE = Path(__file__).resolve().parent


class Subdivision(unittest.TestCase):
    def setUp(self):
        self.keys = np.random.default_rng(728).uniform(-1, 1, (137, 3)).astype("f")
        self.index = np.roll(np.arange(len(self.keys)), 11)
        self.live = self.keys[self.index].copy()

    def test_same_material_after_opensubdiv_reorders(self):
        capture = np.random.default_rng(214).uniform(-24, 24, (146, len(self.keys), 3))
        self.live[8, 2] += TOL * 0.5
        order = correspondence(self.keys, self.live)
        np.testing.assert_array_equal(order, self.index)
        self.assertLessEqual(error(self.keys[order], self.live), TOL)
        np.testing.assert_array_equal(capture[:, order], capture[:, self.index])
        np.testing.assert_array_equal(correspondence(self.keys, self.keys), np.arange(137))

    def test_no_spatial_rematch_after_first_frame(self):
        order = correspondence(self.keys, self.live)
        for bad in (np.roll(self.live, 1, axis=0), self.live[:-1], self.live + 2 * TOL):
            with self.assertRaises(ValueError):
                error(self.keys[order], bad)

    def test_gaps_repeats_ambiguity_nonfinite(self):
        for new in (
            self.live[:-1],
            self.live + 2 * TOL,
            np.vstack((self.live[0], self.live[1:-1], self.live[0])),
        ):
            with self.assertRaises(ValueError):
                correspondence(self.keys, new)
        for bad in (np.nan, np.inf):
            test = self.live.copy()
            test[2, 0] = bad
            with self.assertRaises(ValueError):
                correspondence(self.keys, test)
        test = self.keys.copy()
        test[0] = test[1] + 2 * TOL
        with self.assertRaises(ValueError):
            correspondence(test, test)

    def test_incomplete_receipts(self):
        row = dict(
            material_script="test",
            frames=146,
            material_frames=146,
            vertices=10,
            reindexed=6,
            max_material_error=0.0,
            max_delta_mm=0.005,
        )
        check_receipt(row, "test")
        for key, value in (
            ("material_script", "other"),
            ("material_frames", 145),
            ("frames", 145),
            ("reindexed", 11),
            ("reindexed", -2),
            ("max_material_error", 1.01 * TOL),
            ("max_delta_mm", 0.0101),
            ("max_delta_mm", float("nan")),
        ):
            with self.assertRaises(ValueError):
                check_receipt({**row, key: value}, "test")

    def test_one_deliberate_error_is_detected_on_each_arm(self):
        proof = json.loads((HERE / "cheers-hand-probe.json").read_bytes())
        self.assertEqual(proof["shot"], "28d")
        self.assertEqual(
            proof["control"], dict(frame=146, live_vertex=119, axis="Y", offset_mm=0.1)
        )
        for path, expected in proof["scripts"].items():
            self.assertEqual(sha256((HERE / path).read_bytes()).hexdigest(), expected)
        self.assertEqual(set(proof["hands"]), {"Senior", "Lead", "Bob", "Pony", "Host", "Junior"})
        for row in proof["hands"].values():
            check_receipt(row, proof["scripts"]["cheers_hand_ids.py"])
            self.assertAlmostEqual(row["shifted_delta_mm"], 0.1, delta=0.011)

    def test_published_take_if_present(self):
        p = HERE / "cheers-exchange-clearance.json"
        if not p.is_file():
            self.skipTest("No published exchange yet")
        report = json.loads(p.read_bytes())
        source = sha256((HERE / "cheers_hand_ids.py").read_bytes()).hexdigest()
        hands = report["hands"]
        self.assertEqual(set(hands), {"Senior", "Lead", "Bob", "Pony", "Host", "Junior"})
        probe = json.loads((HERE / "cheers-hand-probe.json").read_bytes())
        for name, info in hands.items():
            check_receipt(info, source)
            for key in ("source", "vertices", "frames"):
                self.assertEqual(probe["hands"][name][key], info[key])
        self.assertEqual(sum(r["vertices"] * r["frames"] for r in hands.values()), 6249968)


if __name__ == "__main__":
    unittest.main()
