"""Check bone weighting, shutter gates and unmodified close-up reuse."""

import os
from pathlib import Path
import unittest

import numpy as np

import stride_cuff
import stride_fit
from stride_stage import POSE, sha
from apply_take import load
from motion_guide import source
from sizing import CHART


class Cuff(unittest.TestCase):
    def test_symmetric_and_normalized(self):
        c = CHART["Lead"]
        a = np.arange(64) * np.pi / 32
        depth = np.linspace(-42, 30, 16)[:, None]
        ring = np.stack(
            np.broadcast_arrays(
                c.ankle[0] + 24 * np.sin(a), c.ankle[1] + 27 * np.cos(a), c.ankle[2] + depth
            ),
            axis=-1,
        )
        mirror = np.array([-1, 1, 1])
        left, weights = stride_cuff.fit(c.ankle, c.knee, ".L", ring)
        right, rw = stride_cuff.fit(c.ankle, c.knee, ".R", ring * mirror)
        np.testing.assert_allclose(left * mirror, right)
        np.testing.assert_allclose(weights["Shin.L"], rw["Shin.R"])
        np.testing.assert_allclose(weights["Shin.L"] + weights["Foot.L"], 1)
        roll = weights["Shin.L"].reshape(16, 64)
        self.assertTrue((roll[0] == 1).all())
        self.assertTrue((roll[-1] == 0).all())
        self.assertTrue((np.diff(roll, axis=0) <= 0).all())
        np.testing.assert_allclose(left[:, :, 2], ring[:, :, 2])
        np.testing.assert_allclose(left[-1, :, :2].mean(0), ring[-1, :, :2].mean(0))
        r0 = np.ptp(ring[-1, :, 0])
        r1 = np.ptp(left[-1, :, 0])
        self.assertAlmostEqual(r1 / r0, 0.91)

    def test_published_ankle_check(self):
        r = stride_fit.read(Path(__file__).with_name("stride-ankles-23.json"))
        stride_fit.check_cuff(r)
        self.assertEqual(len(r["hits"]["before"]), 299)
        self.assertEqual(len(r["intersects"]["before"]), 89)
        self.assertEqual(r["intersects"]["before"], sorted({v[0] for v in r["hits"]["before"]}))
        self.assertEqual(len({tuple(v[:3]) for v in r["hits"]["before"]}), 299)
        self.assertEqual({i for f, i, s, n in r["hits"]["before"] if f == 50}, set(r["offsets"]))

    def test_wrong_ankle_checks_rejected(self):
        d = dict(
            shot="23",
            actor="Lead",
            pose=POSE,
            frames=116,
            samples=348,
            checks_each=696,
            offsets=[-0.175, 0.0, 0.175],
            algorithm=sha(Path(stride_cuff.__file__)),
            hits={"before": [[50, 0.0, "L", 636]], "after": []},
            intersects={"before": [50], "after": []},
        )
        stride_fit.check_cuff(d)
        for k, v in (
            ("samples", 116),
            ("pose", "old"),
            ("algorithm", "unknown"),
            ("hits", {"before": d["hits"]["before"], "after": [[50, 0.175, "L", 1]]}),
        ):
            with self.assertRaises(ValueError):
                stride_fit.check_cuff({**d, k: v})

    @unittest.skipUnless(os.getenv("KANPAI_STRIDE_23"), "needs completed shot 23 motion")
    def test_visibility(self):
        work = Path(os.environ["KANPAI_STRIDE_23"])
        t = load(source(work, "23", "Lead"), work)
        data = stride_fit.visibility(t)
        self.assertEqual(data["first_reused"], 84)
        self.assertGreater(min(data["projected_min_y_px"][83:]), 720 + stride_fit.GUARD)
        self.assertLess(data["projected_min_y_px"][82], 720 + stride_fit.GUARD)


if __name__ == "__main__":
    unittest.main()
