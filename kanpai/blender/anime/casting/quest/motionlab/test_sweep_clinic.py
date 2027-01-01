"""Take 15. Separate the fingers, preserve the wrist, keep the eyes in focus."""

import json
from pathlib import Path
import unittest
import numpy as np

import sweep_clinic as clinic


class ConsultationTests(unittest.TestCase):
    def setUp(self):
        folder = Path(clinic.__file__).parent
        self.doc = json.loads((folder / "kanpai-sweep-clinic.json").read_text())
        self.rig = json.loads((folder / "kanpai-sweep-rig.json").read_text())
        self.take = {"count": 116, "settings": [dict(reaction=clinic.settings())]}

    def test_release_both_hands_after_the_point(self):
        n = np.arange(1, 117)
        right, rc = clinic.phrase(n, -1)
        left, lc = clinic.phrase(n, 1)
        self.assertTrue(np.all(right[:48] == 0.0))
        self.assertTrue(np.all(left[:50] == 0.0))
        self.assertGreater(right[49, -1], 0)
        for fan, curl in [(right, rc), (left, lc)]:
            self.assertTrue(np.all(np.diff(fan[58]) > 0))
            self.assertTrue(np.all(np.diff(curl[58]) > 0))
            self.assertTrue(np.all(fan[89:] == 0.0))
            self.assertGreater(curl[89, -1], 14.0)
            self.assertTrue(np.all(curl[-1] == 0.0) if fan is right else np.all(curl[-1] < 0.3))
            self.assertLess(np.abs(np.diff(fan, axis=0)).max(), 1.6)
        with self.assertRaises(ValueError):
            clinic.phrase(n, 2)

    def test_reject_a_rigid_wrist_or_a_sudden_twist(self):
        for side in (".L", ".R"):
            arm = self.doc["gesture"]["arms"][side]
            for name, bad in (("roll_deg", 0), ("roll_deg", 58), ("step_mm", 12)):
                original = arm[name]
                arm[name] = bad
                with self.assertRaises(ValueError):
                    clinic.check(self.doc)
                arm[name] = original

    def test_same_occluders_and_a_visible_control_for_both_fits(self):
        report = json.loads(Path(__file__).with_name("kanpai-sweep-yoke.json").read_bytes())
        self.assertEqual(clinic.check_coat(report), 10)
        start = report["rows"][0]
        start["initial"]["shirt_at_armhole"] = 0
        with self.assertRaises(ValueError):
            clinic.check_coat(report)
        start["initial"]["shirt_at_armhole"] = 3
        start["retracted"]["neck"] += 33
        with self.assertRaises(ValueError):
            clinic.check_coat(report)

    def test_keep_the_hand_explaining_the_chart(self):
        self.doc["explanation"]["step_mm"] = 7.0
        with self.assertRaisesRegex(ValueError, "free hand"):
            clinic.check(self.doc)

    def test_limit_the_rack_towards_the_nearer_hand(self):
        self.assertEqual(clinic.closer(1.67, [1.69, 1.75]), 1.67)
        self.assertAlmostEqual(clinic.closer(1.67, [0.73, 0.9]), 1.572)
        self.assertAlmostEqual(clinic.closer(1.67, [1.45, 1.49]), 1.611)

    def test_both_actors_and_all_fingers_are_tested(self):
        self.assertEqual(clinic.check(self.doc), 464)
        self.assertIn("464", clinic.require(self.take, self.doc, self.rig))
        self.doc["original"]["intersections"].pop()
        with self.assertRaises(ValueError):
            clinic.check(self.doc)

    def test_reject_contact_or_missing_validation(self):
        self.doc["revised"]["Senior"]["intersections"] = [[62, "Arm.L", 1]]
        with self.assertRaises(ValueError):
            clinic.check(self.doc)
        del self.doc["revised"]["Senior"]
        with self.assertRaises(ValueError):
            clinic.check(self.doc)

    def test_reject_a_splice_from_the_previous_clinic_insert(self):
        for bad in ({}, {"reaction": dict(clinic.settings(), insert=[47, 73])}):
            with self.assertRaises(ValueError):
                clinic.require(
                    dict(self.take, settings=[*self.take["settings"], bad]), self.doc, self.rig
                )
        self.rig["15"]["actors"]["Lead"]["reaction"]["arms"][".R"]["wrist_drift_mm"] = 0.37
        with self.assertRaises(ValueError):
            clinic.require(self.take, self.doc, self.rig)


if __name__ == "__main__":
    unittest.main()
