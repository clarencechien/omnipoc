"""Protect the supporting hands, the prop clearance and the order of the reactions."""

import copy
import json
from pathlib import Path
import unittest

import sweep_listener_check as qa
from sweep_listener import ACTORS, REVISION


class ListenerTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("kanpai-sweep-listeners.json").read_bytes())
        self.takes = {shot: dict(settings=[dict(listeners=REVISION)]) for shot in ACTORS}

    def check(self):
        return qa.require(self.takes, self.data)

    def test_complete(self):
        self.assertIn("1,308", self.check())
        for shot, people in ACTORS.items():
            for name in people:
                record = self.data[shot][name]
                self.assertEqual(record["rest"]["arm"], "Arm.R" if name == "Junior" else "Arm.L")
                self.assertEqual(record["against_lead"], 144 * qa.LENGTH[shot])
        self.assertEqual(self.data["09"]["Senior"]["reply"]["cue"], 35)
        self.assertEqual(
            [self.data["28b"][name]["reply"]["cue"] for name in ("Junior", "Senior")], [62, 86]
        )

    def test_comparison_cannot_drop_the_old_overlap(self):
        trial = self.data["09"]["Senior"]["before_separation"]
        self.assertEqual(trial["ticks"], [78, 79, 80, 81, 82])
        trial["contacts"].pop()
        with self.assertRaises(ValueError):
            self.check()

    def test_space_for_the_speaker(self):
        from sweep_listener import lens

        self.assertLess(lens("12", 100), 1)
        self.assertEqual(lens("09", 80), 1)
        self.assertLess(lens("28b", 27), 1)
        for tick in range(28, 117):
            self.assertEqual(lens("28b", tick), 1)

    def test_mixed_prints(self):
        self.takes["28b"]["settings"].append({})
        with self.assertRaises(ValueError):
            self.check()
        self.takes["28b"]["settings"].pop()
        del self.data["09"]["Senior"]
        with self.assertRaises(ValueError):
            self.check()

    def test_both_hands_and_arms(self):
        senior = self.data["28b"]["Senior"]
        for key, value in [
            ("against_lead", 0),
            ("checks", 144),
            ("touch", [[1, "Arm.R", "handle", 2]]),
            ("watch", {}),
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                qa.check("28b", "Senior", dict(senior, **{key: value}))
        for side in (".L", ".R"):
            r = copy.deepcopy(senior)
            r["wrists"][side]["upper_contact_ticks"] = [77]
            with self.assertRaises(ValueError):
                qa.check("28b", "Senior", r)

    def test_sliding_and_stiff_hands(self):
        data = self.data["28b"]["Junior"]
        for key, value in [("pad_drift_mm", [0.01, 1]), ("hold", [1, 115]), ("arm", "Arm.L")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                qa.check("28b", "Junior", dict(data, rest=dict(data["rest"], **{key: value})))
        for key, value in [
            ("cue", 86),
            ("max_step_mm", 14),
            ("palm_z", [-0.5, -0.5, -0.5]),
            ("travel_z_mm", 1),
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                qa.check("28b", "Junior", dict(data, reply=dict(data["reply"], **{key: value})))


if __name__ == "__main__":
    unittest.main()
