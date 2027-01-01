"""Guard the keycaps, desk edge and end of the seated turn in 04."""

from copy import deepcopy
import json
from pathlib import Path
import unittest

import numpy as np

import sweep_desk as desk
import sweep_keys as keys


class KeyTests(unittest.TestCase):
    def test_only_the_touched_caps_move(self):
        q = np.array([[-90.8, -486, 756.2], [0.0, -417.0, 756.5], [135.0, -422.0, 765.0]])
        pressed = keys.pressure(q)
        self.assertEqual(keys.travel_mm(pressed), [[3, 3, 2.3], [0, 7, 2.0]])
        self.assertEqual(keys.travel_mm(keys.pressure(q + [0.0, 0.0, 6.0])), [])
        self.assertEqual(len(keys.LAYOUT), 69)
        self.assertEqual(len(set(k[:2] for k in keys.LAYOUT)), 69)
        with self.assertRaisesRegex(ValueError, "keyboard travel"):
            keys.pressure(q - [0.0, 0.0, 3.0])
        with self.assertRaises(ValueError):
            keys.pressure([[0.0, 0.0, np.nan]])

    def test_letters_and_tops_rigid_bases_seated_nonsequential_pickups(self):
        # One row for each real key, repeated points at base, shoulder and top.
        centers = np.array([[x, y, 755.0] for _, _, x, y, _, _ in keys.LAYOUT])
        caps = np.repeat(centers[:, None], 144, axis=1)
        caps[:, :, 2] = np.repeat([752.0, 757.0, 758.0], 48)
        letters = np.repeat((centers[:-1] + [-3.0, -2.0, 3.1])[:, None], 8, axis=1)
        self.assertTrue(np.allclose(keys.align(caps.reshape(-1, 3), 144), caps))
        self.assertTrue(np.allclose(keys.align(letters.reshape(-1, 3), 8), letters))
        with self.assertRaises(ValueError):
            keys.align(letters[::-1].reshape(-1, 3), 8)
        rest = np.zeros(len(caps))
        down = rest.copy()
        down[4] = keys.TRAVEL
        pressed = keys.displace(caps, down).reshape(caps.shape)
        words = keys.displace(letters, down).reshape(letters.shape)
        self.assertTrue(np.allclose(pressed[:, 0], caps[:, 0]))
        self.assertAlmostEqual(pressed[4, -1, 2], 758.0 - keys.TRAVEL)
        self.assertAlmostEqual(pressed[4, 48, 2], 757.0 - keys.TRAVEL)
        self.assertAlmostEqual(words[4, 3, 2] - pressed[4, -1, 2], 0.1)
        self.assertTrue(np.array_equal(keys.displace(caps, rest), caps.reshape(-1, 3)))
        self.assertTrue(np.array_equal(keys.displace(caps, down), pressed.reshape(-1, 3)))
        down[1] = np.inf
        with self.assertRaises(ValueError):
            keys.displace(caps, down)

    def test_sides_retract_at_different_times(self):
        for tag, i in desk.BEATS.items():
            p = desk.pulse(np.arange(1, 118), i)
            self.assertEqual(p[i - 1], 1.0)
            self.assertEqual(p[i - 1 + desk.DURATION], 0)
            self.assertEqual(p[i - 1 - desk.DURATION], 0)
            self.assertTrue(
                np.allclose(p[i - 1 - desk.DURATION : i - 1], p[i : i + desk.DURATION][::-1])
            )
        self.assertEqual(desk.BEATS[".L"] - desk.BEATS[".R"], 8)


class DeskTests(unittest.TestCase):
    def setUp(self):
        def read(name):
            return json.loads(
                Path(desk.__file__).with_name(f"kanpai-sweep-{name}.json").read_bytes()
            )

        self.doc = read("desk")
        self.rig = read("rig")
        self.take = {
            "count": 117,
            "settings": [dict(keycaps=keys.REVISION, desk_release=desk.REVISION)],
            "keyboard_mm": deepcopy(self.doc["final"]["keyboard_mm"]),
        }

    def test_check_beyond_the_visible_desk(self):
        self.assertIn("936", desk.require(self.take, self.doc, self.rig))
        self.assertLess(self.doc["initial"]["nearest_mm_at_tick"][".R"][0], -70.0)
        for side in (".L", ".R"):
            self.assertGreater(self.doc["final"]["nearest_mm_at_tick"][side][0], 0)
        self.assertTrue(self.take["keyboard_mm"][27])
        for patch in (
            dict(ticks=[1, 45]),
            dict(checked=116),
            dict(pairs=935),
            dict(other=[[117, ".R", "Swivel"]]),
            dict(solid=[[52, "Arm.R"]]),
            dict(hands={".R": [52], ".L": []}),
        ):
            bad = deepcopy(self.doc)
            bad["final"].update(patch)
            with self.assertRaises(ValueError):
                desk.check(bad)

    def test_reject_an_earlier_take_or_a_stalled_switch(self):
        for changes in [dict(desk_release="original"), dict(keycaps="static")]:
            take = deepcopy(self.take)
            take["settings"].append({**take["settings"][0], **changes})
            with self.assertRaises(ValueError):
                desk.require(take, self.doc, self.rig)
        for patch in [
            [],
            [[3, 13, 1.1]],
            [[1, 1, 2.0], [1, 1, 2.0]],
            [[0, 5, 3.0]],
            [[1, 5, float("nan")]],
            None,
        ]:
            take = deepcopy(self.take)
            take["keyboard_mm"][27] = patch
            with self.assertRaises(ValueError):
                desk.require(take, self.doc, self.rig)
        self.take["keyboard_mm"][64] = [[3, 12, 1.0]]
        with self.assertRaises(ValueError):
            desk.require(self.take, self.doc, self.rig)

    def test_refuse_stiff_joint_or_bad_reach(self):
        for key, value in (("elbow_deg", 141.0), ("wrist_deg", 35.0)):
            rig = deepcopy(self.rig)
            rig["04"]["actors"]["Lead"]["arms"][".R"][key] = value
            with self.assertRaises(ValueError):
                desk.require(self.take, self.doc, rig)


if __name__ == "__main__":
    unittest.main()
