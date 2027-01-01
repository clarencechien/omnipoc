from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json
import unittest

import numpy as np

import sweep_contact as touch
import sweep_prop_grip as hand
from joints import length, point, rigid, yr, zr
from score import LENGTH


class Fixtures(unittest.TestCase):
    def test_repeated_frame_cannot_hide_a_gap(self):
        frames = tuple(range(1, LENGTH["08"] + 1))
        self.assertEqual(touch.frame_range("08", frames), frames)
        self.assertEqual(touch.frame_range("08", [1, 36, 124]), (1, 36, 124))
        for seq in ((), [0, 36], [8, 125], [2, 1], frames[:35] + (35,) + frames[36:]):
            with self.assertRaisesRegex(ValueError, "increasing"):
                touch.frame_range("08", seq)

    def test_lever_motion_keeps_its_pivot(self):
        r = hand.WOOD
        p = np.column_stack((r[:, 2] * 0.6, r[:, 2] * 0.8, r[:, 0])) * 0.001
        turned = hand.turn_stem(hand.EBONY, p)
        np.testing.assert_allclose(turned[:, 2], r[:, 1] * 0.001)
        np.testing.assert_allclose(length(turned[:, :2]), r[:, 2] * 0.001)
        np.testing.assert_allclose(turned[:, 0] / turned[:, 1], 0.75)
        shaft = np.array([[0.011, 0.0, 0.0], [0.011, 0.0, 0.079], [0.016, 0.0, 0.086]])
        np.testing.assert_allclose(hand.turn_stem(hand.CHROME, shaft)[:2], shaft[:2])
        bands = np.array([[0.018, 0.0, 0.067], [0.025, 0.0, 0.163]])
        np.testing.assert_allclose(hand.turn_stem(hand.BRASS, bands)[:, 2], [0.051, 0.190])
        with self.assertRaises(ValueError):
            hand.turn_stem(hand.EBONY, p[:-1])

    def test_flask_rotates_in_the_hand_and_liquid_follows_the_rim(self):
        a = np.linspace(0, 1.6, 116)
        points = np.column_stack((0.12 * a, 0.43 + a * 0.03, 0.11 + a * 0.015))
        parent = rigid(zr(0.4 * a), points)
        post = rigid(yr(-1.7 + a) @ zr(0.17), points - 0.07)
        m = parent @ post
        p = point(m, [0.0, 0.0, 0.062])
        t = SimpleNamespace(props={".R": post.copy()}, world=parent, pot=m.copy(), lip=p.copy())
        d = hand.seat_flask(t, ".R")
        self.assertAlmostEqual(d, float(np.linalg.norm(hand.SEAT_MM)), places=4)
        np.testing.assert_allclose(
            point(np.linalg.inv(m), t.lip),
            np.tile(np.array([0.0, 0.0, 0.062]) + hand.SEAT_MM * 0.001, (len(a), 1)),
        )
        np.testing.assert_allclose(t.pot[:, :3, :3], m[:, :3, :3])
        np.testing.assert_allclose(t.pot, parent @ t.props[".R"])
        t.lip[54, 2] += 0.0005
        with self.assertRaisesRegex(ValueError, "spout"):
            hand.seat_flask(t, ".R")


class PropChecks(unittest.TestCase):
    def setUp(self):
        folder = Path(__file__).parent
        self.rig = json.loads((folder / "kanpai-sweep-rig.json").read_bytes())
        self.reports = {
            k: json.loads((folder / f"kanpai-sweep-contact-{k}.json").read_bytes())
            for k in touch.CAST
        }
        self.takes = {k: dict(count=LENGTH[k], settings=[hand.settings(k)]) for k in touch.CAST}

    def test_frames_and_hidden_grip_changes(self):
        self.assertIn("472", touch.require(self.takes, self.reports, self.rig))
        for k, take in self.takes.items():
            bad = deepcopy(self.takes)
            bad[k]["settings"].append({})
            with self.assertRaisesRegex(ValueError, "versions"):
                touch.require(bad, self.reports, self.rig)
            report = self.reports[k]
            for change in (
                dict(checked=LENGTH[k] - 1),
                dict(parts=report["parts"][:-1]),
                dict(intersects=[[36, 7]]),
                dict(digit_pairs=[[4, [[1, 2]]]]),
                dict(largest_nearest_mm=float("nan")),
            ):
                with self.subTest(shot=k, change=change), self.assertRaises(ValueError):
                    touch.check(k, dict(report, **change))
        f = self.rig["25"]["actors"]["Lead"]["prop_fitting"]
        f["spout_shift_mm"] = 0.0
        with self.assertRaisesRegex(ValueError, "rim"):
            touch.require(self.takes, self.reports, self.rig)

    def test_towel_hits_a_glass_only_once(self):
        row = self.reports["08"]
        self.assertEqual(row["before_intersections"], 124)
        for change in (
            dict(cotton_or_glass=[[36, "cotton", "Tankard | foot.003"]]),
            dict(orders=0),
            dict(wood_mm=-0.01),
            dict(orders=row["orders"] - 1),
        ):
            with self.assertRaises(ValueError):
                touch.check("08", dict(row, **change))

    def test_flask_needs_an_opposing_finger(self):
        record = self.reports["25"]
        pre = deepcopy(record)
        pre["upper_mm"][2] = [4.5259, 4.5275, 4.5442]
        with self.assertRaisesRegex(ValueError, "middle finger"):
            touch.check("25", pre)
        for field, value in (
            ("step_deg", 2),
            ("tip_shift_mm", [2, 20]),
            ("pip_deg", [70, 99]),
            ("dip_deg", [77, float("nan")]),
        ):
            rig = deepcopy(self.rig)
            rig["25"]["actors"]["Lead"]["prop_fitting"]["middle"][field] = value
            with self.assertRaisesRegex(ValueError, "middle finger"):
                touch.require(self.takes, self.reports, rig)

    def test_check_the_explanation_and_both_patient_hands_against_the_chart(self):
        for arm in ("Senior.R", "Lead.R", "Lead.L"):
            report = self.reports["15"]
            hits = {**report["other_hands"], arm: [[74, 2]]}
            with self.assertRaisesRegex(ValueError, "other three"):
                touch.check("15", dict(report, other_hands=hits))

    def test_paper_must_be_supported_on_both_sides(self):
        record = self.reports["15"]
        record["upper_mm"][1][2] = 5.1
        with self.assertRaisesRegex(ValueError, "pinch"):
            touch.check("15", record)


if __name__ == "__main__":
    unittest.main()
