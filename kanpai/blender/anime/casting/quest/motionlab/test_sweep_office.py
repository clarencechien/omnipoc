"""The card and rolled sleeve need room for a moving wrist on one side."""

import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import unittest
import numpy as np

import sweep_stage
import sweep_office as office
import sweep_barrel as barrel
from score import LENGTH


class Office(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).with_name("kanpai-sweep-office.json")
        cls.proof = json.loads(path.read_text())

    def test_protect_tight_side_and_move_buttons(self):
        theta = np.arange(68) * 2 * np.pi / 68
        jacket = np.zeros((81, 68, 3), dtype=float)
        jacket[:, :, 0] = -0.25 + 0.065 * np.cos(theta)
        jacket[:, :, 1] = 0.055 * np.sin(theta)
        jacket[:, :, 2] = np.linspace(0.0, 0.54, 81)[:, None]
        for k, clearance in office.CLEARANCE.items():
            trim = office.trim(clearance)
            self.assertLessEqual(trim.max(), 10.5)
            self.assertGreater(trim.max(), 8.0)
            self.assertLess(trim.min(), 0.01)
            self.assertGreaterEqual(trim.min(), 0.0)
            a = SimpleNamespace(shot=k, who="Lead", axes=np.ones(3))
            test = jacket.copy()
            barrel.tailor_panel(a, "Set sleeve.L", test)
            np.testing.assert_array_equal(jacket, test)
            barrel.tailor_panel(a, "Set sleeve.R", test)
            self.assertEqual(a.working_jacket, office.REVISION)
            np.testing.assert_array_equal(jacket[:, :, 2], test[:, :, 2])
            np.testing.assert_array_equal(jacket[:60], test[:60])
            point = jacket[-3, 39]
            tip = barrel.move_button(a, "Kissing button", point)
            np.testing.assert_allclose(tip, test[-3, 39])
            self.assertGreater(np.linalg.norm(tip - point), 0.005)
            self.assertFalse(barrel.office(k, "Senior"))
        self.assertFalse(barrel.office("28a", "Lead"))
        self.assertFalse(barrel.office("12", "Lead"))

    def test_invalid_surface_samples(self):
        for s in (np.ones((1, 17)), np.ones((2, 16)), np.zeros((2, 17)), np.full((2, 17), np.nan)):
            with self.assertRaises(ValueError):
                office.trim(s)

    def test_check_each_baked_wrist(self):
        office.validate(self.proof)
        for k in office.CLEARANCE:
            for change in (
                lambda r: r["pattern_ticks"].pop(),
                lambda r: r["both"].update(checked=70),
                lambda r: r["both"].update(upper_contact_ticks=[37]),
                lambda r: r["both"]["jacket_to_arm_mm"].__setitem__(0, 0.2),
                lambda r: r["both"]["jacket_to_shirt_mm"].__setitem__(2, 25.0),
                lambda r: r["both"]["edge_mm"].__setitem__(1, 5.0),
            ):
                report = deepcopy(self.proof)
                change(report["shots"][k])
                with self.assertRaises(ValueError):
                    office.validate(report)

    def test_first_two_closeups_have_to_reach_the_cut(self):
        takes = {
            k: dict(
                office_ticks=list(range(1, LENGTH[k] + 1)),
                settings=[dict(right_jacket=office.REVISION)],
            )
            for k in office.CLEARANCE
        }
        office.require(takes, self.proof)
        takes["17"]["office_ticks"] = list(range(1, 76))
        office.require(takes, self.proof)
        for k in takes:
            bad = deepcopy(takes)
            bad[k]["office_ticks"].pop()
            with self.assertRaises(ValueError):
                office.require(bad, self.proof)
            bad = deepcopy(takes)
            bad[k]["settings"][0]["right_jacket"] = "test sleeve"
            with self.assertRaises(ValueError):
                office.require(bad, self.proof)


if __name__ == "__main__":
    unittest.main()
