"""The side exercise must use the exact shoe targets from the release."""

from copy import deepcopy
import json
import os
from pathlib import Path
import unittest

import numpy as np

import stride_load as load
from stride_load_edit import caption
from stride_rhythm import M

BAKE = os.environ.get("KANPAI_STRIDE_30A")
ORIGINAL = os.environ.get("KANPAI_TAKE")


class Phase(unittest.TestCase):
    def test_alternation(self):
        mask = np.zeros((2, 72), bool)
        mask[0, :17] = True
        mask[0, 27:41] = True
        mask[0, 53:] = True
        mask[1, 16:28] = True
        mask[1, 40:54] = True
        starts, sign, u = load.contacts(mask)
        np.testing.assert_array_equal(starts, [16, 27, 40, 53])
        self.assertEqual(sign, -1)
        np.testing.assert_array_equal(u[starts], np.arange(4))
        self.assertTrue(np.all(np.diff(u) > 0))
        mask[0, 39] = False
        with self.assertRaises(ValueError):
            load.contacts(mask)

    def test_bad_support(self):
        m = np.ones((2, 72), bool)
        for mask in [m, m[:, :60], m & False]:
            with self.assertRaises(ValueError):
                load.contacts(mask)
        m[0, 5:12] = False
        m[0, 20:30] = False
        with self.assertRaises(ValueError):
            load.contacts(m)


@unittest.skipUnless(BAKE and ORIGINAL, "Load 30a and the sole mesh to check contact")
class Trial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = Path(BAKE)
        cls.t = load.load(load.source(p, "30a", "Lead"), p)
        with np.load(Path(ORIGINAL) / "soles.npz", allow_pickle=False) as archive:
            cls.soles = dict(archive)
        cls.row = json.loads((M / "stride-30a.json").read_text())["production"]["checks"]["group"][
            "actors"
        ]["Lead"]
        cls.before = load.review(cls.t, cls.soles, cls.row)
        cls.q = load.study(cls.t, cls.soles)
        cls.after = load.review(cls.q, cls.soles, cls.row)

    def test_no_contact_edits(self):
        t, q = self.t, self.q
        self.assertEqual(self.row["pose"], load.source_digest(t))
        self.assertEqual(self.before["metrics"], self.row["after"])
        np.testing.assert_array_equal(t.world, q.world)
        for side in load.SIDES:
            name = "Foot" + side
            np.testing.assert_allclose(t.world_at(name), q.world_at(name), rtol=0, atol=1e-8)
        for key in t.parents:
            if not key.startswith(("Thigh.", "Shin.", "Pelvis")):
                np.testing.assert_array_equal(t.R[key], q.R[key])
        np.testing.assert_allclose(
            load.gaps(t, self.soles), load.gaps(q, self.soles), rtol=0, atol=1e-8
        )
        self.assertEqual(self.after["metrics"]["sole_shift_mm"], 0)
        self.assertEqual(self.after["metrics"]["double"], self.before["metrics"]["double"])

    def test_delayed_response_and_tradeoff(self):
        events = self.after["response"]["landings"]
        self.assertEqual(len(events), 5)
        for item in events:
            self.assertEqual(item["local_low_offset"], 2)
            self.assertTrue(3 < item["next_four_drop_mm"] < 4.5)
            self.assertTrue(8 < item["next_four_flex_deg"] < 12)
        field = "peak_vertical_second_difference_mm"
        self.assertLess(self.after[field], self.before[field])
        self.assertLess(self.after["metrics"]["peak_shin_deg"], 8.0)
        # The price of this exaggerated contact study is greater shank acceleration.
        self.assertGreater(
            self.after["metrics"]["shin_accel_p95"], self.before["metrics"]["shin_accel_p95"]
        )

    def test_labels_use_the_loaded_leg_and_real_frames(self):
        doc = dict(before=self.before, after=self.after)
        for i, tag in [(12, "左"), (24, "右"), (37, "左"), (49, "右"), (61, "左")]:
            labels = [v[-1] for v in caption(doc, i, "slow")]
            self.assertEqual(labels.count(tag + "腳著地"), 2)
        rows = [v[-1] for v in caption(doc, 39, "still")]
        self.assertIn("左膝  15.8°", rows)
        self.assertIn("左膝  28.7°", rows)

    def test_reject_unapproved_actor(self):
        other = deepcopy(self.t)
        other.who = "Junior"
        with self.assertRaises(ValueError):
            load.study(other, self.soles)


if __name__ == "__main__":
    unittest.main()
