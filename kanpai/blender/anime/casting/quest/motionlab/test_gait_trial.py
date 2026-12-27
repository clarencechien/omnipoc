"""Regressions for the optional Gait Motion comparison, separate from the MV."""

import hashlib
import json
import os
from pathlib import Path
import unittest

import numpy as np

from gait_trial import experiment, N, UPSTREAM, reorient, cycle

HERE = Path(__file__).resolve().parent


class Comparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((HERE / "gait-23.json").read_bytes())
        src = (HERE / "kanpai-gait-23.html").read_text()
        cls.player = json.loads(src.split("const data=", 1)[1].split(";\n", 1)[0])
        cls.meta = json.loads((HERE / "kanpai-gait-23.json").read_bytes())

    def test_timing(self):
        r = self.report
        self.assertEqual(r["source"], UPSTREAM)
        self.assertEqual(r["landing_frames"], [1, 11, 21, 31, 40, 50, 60])
        self.assertEqual(self.meta["shared_frames"], r["landing_frames"][1:])
        self.assertAlmostEqual(r["cadence"], 60 * 6 * 25 / (N - 1), places=2)
        self.assertEqual(r["source_zero_based_mix_onset"], [138, 147])
        self.assertEqual(self.player["metrics"], r["metrics"])
        self.assertEqual(len(self.player["travel"]), N)
        self.assertEqual(self.player["travel"][-1], round(1000 * r["route_m"]))

    def test_feet_and_upper_body(self):
        data = self.player["takes"]
        a, b = data["film"], data["handover"]
        upper = [*range(0, 11), *range(16, 20), *range(25, 30)]
        self.assertEqual(np.asarray(b["p"]).shape, (N, 30, 3))
        np.testing.assert_array_equal(np.asarray(a["p"])[:, upper], np.asarray(b["p"])[:, upper])
        for k, item in data.items():
            m = self.report["metrics"][k]
            self.assertEqual(np.asarray(item["pivots"]).shape, (N, 2, 3))
            floor = np.asarray(item["ground"])
            self.assertEqual(np.count_nonzero(floor.sum(1) == 2), m["double"])
            self.assertTrue(np.all(floor.sum(1) > 0))
            self.assertGreater(m["clearance_min_mm"], 0)
            if k in ("film", "anchored", "handover"):
                self.assertLess(m["sole_shift_mm"]["max"], 0.01)
        self.assertGreater(self.report["metrics"]["default"]["sole_shift_mm"]["median"], 10)
        self.assertEqual(self.report["metrics"]["handover"]["double"], 6)
        self.assertLess(self.report["metrics"]["handover"]["max_ankle_shift_mm"], 20)

    def test_playback(self):
        q = self.meta
        self.assertEqual(
            q["frames"], N * (1 + q["repeat_count"]) + q["hold_extra"] * len(q["shared_frames"])
        )
        self.assertEqual(q["frames"] / q["fps"], q["seconds"])
        for ext, key in (("html", "viewer_sha256"), ("mp4", "sha256")):
            data = (HERE / ("kanpai-gait-23." + ext)).read_bytes()
            if data.startswith(b"version https://git-lfs.github.com/spec/v1"):
                self.assertIn(("oid sha256:" + q[key]).encode(), data)
            else:
                self.assertEqual(hashlib.sha256(data).hexdigest(), q[key])

    @unittest.skipUnless(
        os.getenv("KANPAI_GAIT_EXAMPLES") and os.getenv("KANPAI_TAKE"), "Set the two walk inputs"
    )
    def test_replay_from_the_example(self):
        w = Path(os.environ["KANPAI_TAKE"])
        original = Path(os.environ["KANPAI_GAIT_EXAMPLES"])
        r, versions, _ = experiment(w, original)
        self.assertEqual(r["metrics"], self.report["metrics"])
        a, b = versions["film"], versions["handover"]
        np.testing.assert_array_equal(a.world, b.world)
        np.testing.assert_array_equal(a.case, b.case)
        for name in a.parents:
            if name.startswith(("Shin", "Foot", "Thigh")):
                np.testing.assert_allclose(a.R[name][64:], b.R[name][64:], atol=1e-6)
            else:
                np.testing.assert_array_equal(a.R[name], b.R[name])
                np.testing.assert_array_equal(a.world_at(name), b.world_at(name))
        for pose in reorient(cycle(original), np.arange(N) * 0.6).values():
            for m in pose[:3]:
                np.testing.assert_allclose(np.linalg.det(m), np.ones(N), atol=1e-8)


if __name__ == "__main__":
    unittest.main()
