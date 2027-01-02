"""Verify the glass, projected turns and independently reconstructed digit paths."""

import unittest
from pathlib import Path
from copy import deepcopy
import json
import numpy as np

import sweep_handle as hand


class Holding(unittest.TestCase):
    def test_foreshortening_is_not_an_unbent_joint(self):
        chain = np.array([[0, 0, 0], [1, 0, 0], [2, 0, 1], [3, 0, 1]], float)
        np.testing.assert_allclose(hand.bends(chain), [45, 45])
        np.testing.assert_allclose(hand.bends(chain[:, :2]), [0, 0])
        for arr in [chain[:-1], chain[[0, 1, 1, 3]], np.full_like(chain, np.nan)]:
            with self.assertRaises(ValueError):
                hand.bends(arr)

    def test_same_pose_after_a_pickup_uses_the_new_photograph(self):
        here = Path(__file__).resolve().parent
        data = json.loads((here / "kanpai-sweep-handle.json").read_bytes())
        printed = dict(lo=83, hi=109, sha256=data["print_sha256"])
        pickup = dict(lo=86, hi=86, sha256="x" * 64)
        self.assertIn("13,832", hand.require(dict(sources=[pickup, printed]), here))
        with self.assertRaises(ValueError):
            hand.require(dict(sources=[printed, pickup]), here)

    def test_readback_checks_both_sides_of_the_picture(self):
        d = json.loads(Path(__file__).with_name("kanpai-sweep-handle.json").read_bytes())
        self.assertEqual(hand.check(d), 13832)
        for field in ("post_mm", "frame_px", "range_deg"):
            broken = deepcopy(d)
            broken["digits"]["middle"][field][0][0] += 100
            with self.assertRaises(ValueError):
                hand.check(broken)
        for fail in (
            {"overlap": [[86, ".R", "Tankard | handle", 2]]},
            {"frames": 246},
            {"tests": 0},
        ):
            broken = deepcopy(d)
            broken["glass"].update(fail)
            with self.assertRaises(ValueError):
                hand.check(broken)
        for problem in (
            dict(side=".L"),
            dict(tick=89),
            dict(samples=0),
            dict(lens_mm=70),
            dict(grip_drift_mm=2),
        ):
            with self.assertRaises(ValueError):
                hand.check({**d, **problem})


if __name__ == "__main__":
    unittest.main()
