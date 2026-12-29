"""Regression cases for the 28d raised arm inspection. No Blender required."""

import hashlib
import json
from pathlib import Path
import unittest

import numpy as np

import shoulder_section as cap

M = Path(__file__).resolve().parent


class Projection(unittest.TestCase):
    def test_upper_dip_is_not_depth_or_local_turn(self):
        # A tilted shoulder chord over a 3 mm notch. Include a lower, hidden edge
        # and reverse the second edge to check the direction of traversal.
        pts = np.array([[-1, 5], [0, 3], [1, 7], [-1, 0], [1, 0]], float)
        grid = np.linspace(-1, 1, 257)
        y = cap.upper(grid, pts, np.array([[0, 1], [2, 1], [3, 4]]))
        np.testing.assert_allclose(y[::128], [5, 3, 7])
        self.assertEqual(cap.depth(y), 3)
        self.assertEqual(cap.depth(y + 2.5 * grid - 45), 3)
        self.assertEqual(cap.depth(6 - abs(grid)), 0)

    def test_open_front_and_missing_samples(self):
        closed = cap.edges(2, 3)
        opened = cap.edges(2, 3, np.array([[True, False]]))
        self.assertIn([2, 0], closed.tolist())
        self.assertNotIn([2, 0], opened.tolist())
        self.assertFalse(np.isin(opened, [2, 5]).any())
        with self.assertRaises(ValueError):
            cap.depth(np.array([3, -np.inf, 4]))
        with self.assertRaises(ValueError):
            cap.edges(2, 3, np.ones((2, 3), bool))

    def test_mirrored_views(self):
        xyz = np.array([[0.1, -0.1, 0.05], [0.2, -0.4, 0.0]])
        for u in cap.AZIMUTHS:
            left = cap.projection(1, u)
            right = cap.projection(-1, u)
            np.testing.assert_allclose(left.T @ left, np.eye(2), atol=1e-12)
            np.testing.assert_allclose(xyz @ left, (xyz * [-1, 1, 1]) @ right)

    def test_same_material_column(self):
        q = np.zeros((11, 8, 3))
        q[..., 0] = np.arange(11)[:, None]
        q[2:, 2, 1] = 10
        self.assertEqual(cap.crown(q), 0)
        q[2:, 6, 1] = np.arange(1, 10)
        self.assertEqual(cap.crown(q), 45)
        q[1, 6] = q[0, 6]
        with self.assertRaises(ValueError):
            cap.crown(q)


class Record(unittest.TestCase):
    def test_cast_and_reference(self):
        report = json.loads((M / "cheers-shoulder.json").read_bytes())
        for name, key in (
            ("shoulder_section.py", "probe_sha256"),
            ("cheers-exchange-clearance.json", "base_sha256"),
        ):
            self.assertEqual(hashlib.sha256((M / name).read_bytes()).hexdigest(), report[key])
        self.assertEqual(set(report["cast"]), {"Lead", "Junior", "Bob", "Pony", "Senior", "Host"})
        for r in report["cast"].values():
            self.assertEqual(r["frames"], 146)
            self.assertTrue(1 < r["peak_frame"] <= r["frames"])
            self.assertGreater(r["lift_deg"][1], r["lift_deg"][0])
            self.assertLess(r["max_clavicle_arm_gap_mm"], 0.01)
            for u in cap.AZIMUTHS:
                view = r["projected_dip_mm"][str(u)]
                self.assertGreater(view["span_mm"], 40)
                for key in ("form", *cap.LAYERS):
                    self.assertTrue(0 <= view[key] < view["span_mm"])
        # The examples quoted in the guide use one peak pose and one warp.
        lead = report["cast"]["Lead"]
        self.assertEqual((lead["peak_frame"], lead["top_warp_column"]), (57, 51))
        for key, expected in zip(cap.LAYERS, (30.9, 60.7, 5.0)):
            self.assertAlmostEqual(lead["top_warp_turn_deg"][key][1], expected, delta=0.06)


if __name__ == "__main__":
    unittest.main()
