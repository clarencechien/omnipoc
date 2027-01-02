"""Check the revised fit, the earlier collision and the delivered frame index."""

from copy import deepcopy
from pathlib import Path
import json
import unittest
from types import SimpleNamespace

import numpy as np
import sweep_rally as move, sweep_rally_check as check
import sweep_audit as audit
import sweep_notices as board
import sweep_stage
from score import LENGTH

HERE = Path(__file__).resolve().parent


class ClearOfPonytail(unittest.TestCase):
    def test_limited_to_hero(self):
        for k, name in (("20", "Pony"), ("21", "Lead"), ("20", "Junior")):
            t = SimpleNamespace(shot=k, who=name)
            move.gather(t)
            move.knuckles(t)
            move.salute(t)
            move.ease(t)
            self.assertFalse(hasattr(t, "rally"))
        t = SimpleNamespace(shot="20", who="Lead", props={".L": True})
        for fn in (move.gather, move.knuckles):
            with self.assertRaises(ValueError):
                fn(t)
        t.rally = move.profile()
        a = SimpleNamespace(take=t)
        with self.assertRaises(ValueError):
            move.confirm({"Lead": a})
        a.rally_fold = 6
        with self.assertRaises(ValueError):
            move.confirm({"Lead": a})
        t.celebration_roll = move.REVISION
        self.assertEqual(move.confirm({"Lead": a}), t.rally)

    def test_roll(self):
        ticks = np.arange(1, move.N + 1)
        for tag, peak in ((".R", 52), (".L", -47)):
            angles = move.roll(tag, ticks)
            self.assertTrue(np.all(angles[(ticks <= 79) | (ticks >= 120)] == 0))
            self.assertAlmostEqual(np.max(abs(angles)), abs(peak))
            self.assertTrue(np.all(angles * peak >= 0))
            self.assertLess(np.max(abs(np.diff(angles))), 6)  # 150 degrees/s at 25 fps
        with self.assertRaises(ValueError):
            move.roll("both", ticks)

    def test_render_and_index_scope(self):
        import sweep_motion, sweep_sleeve

        self.assertEqual(move.N, LENGTH["20"])
        pose, elbow = sweep_motion.pump, sweep_sleeve.flexion
        stage = sweep_stage.prepare
        with sweep_stage.fitting("20"):
            self.assertIsNot(pose, sweep_motion.pump)
            self.assertIsNot(elbow, sweep_sleeve.flexion)
            self.assertIs(stage, sweep_stage.prepare)
        with sweep_stage.fitting("10"):
            self.assertIsNot(stage, sweep_stage.prepare)
            self.assertIsNot(elbow, sweep_sleeve.flexion)
            self.assertIs(pose, sweep_motion.pump)
        with sweep_stage.fitting("21"):
            self.assertIs(stage, sweep_stage.prepare)
            self.assertIs(elbow, sweep_sleeve.flexion)
            self.assertIs(pose, sweep_motion.pump)

    def test_projection_at_two_depths(self):
        eye = np.eye(4)
        eye[3] = [0.0, 0.0, 1.0, 0.0]
        locks = np.array([[0.2, 0.0, 2.0], [0.55, 0.0, 5.0]])
        palm = np.array([[0.15, 0.0, 3.0], [0.16, 0.0, 4.0]])
        angle, pixels, bound = check.halfspace(eye, locks, palm)
        self.assertEqual((angle, pixels), (0, 32))
        self.assertAlmostEqual(bound, 125 / np.hypot(1, 0.075), places=3)
        angled = locks.copy()
        angled[0] = palm[0]
        self.assertLessEqual(check.halfspace(eye, angled, palm)[1], 0)
        self.assertEqual(check.halfspace(eye, angled, palm)[2], 0)
        angled[0, 2] = -1
        with self.assertRaises(ValueError):
            check.bound(eye, angled)

    def test_birthday_rises_before_first_clap(self):
        n = LENGTH["10"]
        elbows = np.zeros((n, 3))
        wrists = np.zeros_like(elbows)
        old = wrists.copy()
        elbows[39:41, 2] = 0.105
        arc = {"return_tick": 49, "elbow_41_mm": [17, 105]}
        wrists[47, 0] = 0.005
        result = audit.applause_above(elbows, old, wrists, 0, arc)
        self.assertEqual(result["elbow_above_table_mm"], [105, 105])
        wrists[48, 0] = 0.005
        with self.assertRaises(ValueError):
            audit.applause_above(elbows, old, wrists, 0, arc)
        elbows[39, 2] = 0.01
        with self.assertRaises(ValueError):
            audit.applause_above(elbows, old, old, 0, arc)
        rig = json.loads((HERE / "kanpai-sweep-rig.json").read_bytes())
        a = rig["10"]["actors"]["Senior"]["applause"]
        self.assertEqual(a["from_tick"], 49)
        self.assertEqual(a["max_wrist_vector_error_from_tick_49_mm"], 0)
        self.assertEqual(a["max_relative_error_mm"], 0)


class TurnProof(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.full = json.loads((HERE / "kanpai-sweep-rally.json").read_bytes())
        cls.base = json.loads((HERE / "kanpai-sweep-rig.json").read_bytes())

    def setUp(self):
        self.data = deepcopy(self.full)
        self.take = dict(settings=[dict(rally=move.profile(), notices=board.profile())])

    def test_match_included_take(self):
        report = check.require(self.take, self.data, self.base)
        self.assertIn("馬尾", report)
        self.assertEqual(check.check(self.data)["paper"], 253 * 81 * 124)
        self.assertEqual(self.data["revised"]["comparisons"], 22568)
        self.assertEqual(self.data["paper"]["movement"]["outside_hand_mm"], 0)
        bad = deepcopy(self.base)
        bad["20"]["actors"]["Lead"]["arms"][".L"]["lift_tick"] += 1
        with self.assertRaises(ValueError):
            check.require(self.take, self.data, bad)
        self.take["settings"].append(dict(notices=board.profile()))
        with self.assertRaises(ValueError):
            check.require(self.take, self.data, self.base)

    def test_assemble_rejects_mixed_fittings(self):
        parts = [dict(part=k, revision=move.profile(), result=self.data[k]) for k in check.PARTS]
        self.assertEqual(check.assemble(parts[::-1]), self.data)
        for batch in [parts[:-1], parts[1:] + parts[1:2]]:
            with self.assertRaises(ValueError):
                check.assemble(batch)
        parts[-1]["revision"]["performance"] = "first test"
        with self.assertRaises(ValueError):
            check.assemble(parts)
        self.data["board"]["lens"]["hold"] += 1
        with self.assertRaises(ValueError):
            check.check(self.data)

    def reject(self, *path, value):
        data = deepcopy(self.data)
        entry = data
        for key in path[:-1]:
            entry = entry[key]
        entry[path[-1]] = value
        with self.subTest(path=path):
            with self.assertRaises(ValueError):
                check.check(data)

    def test_control_matters_even_with_valid_new_hands(self):
        self.reject("previous", "hair_intersections", value=[])
        self.reject("previous", "hair_intersections", 0, 0, value=76)
        self.reject("previous", "hair_intersections", 1, 3, value="smile")
        self.reject("previous", "hair_intersections", 2, 4, value=-2)
        self.reject("previous", "support", ".L", 77, value=[0, 10, 40])
        self.reject("previous", "guides", value=0)
        self.reject("previous", "arm_self", value=[])
        self.reject("revised", "support", ".R", 73, value=[10, 7, 19])

    def test_reject_missing_coverage(self):
        for k in check.PARTS:
            self.reject(k, "ticks", value=list(range(1, 124)))
        for key in (
            "between_tests",
            "layer_tests",
            "comparisons",
            "self_tests",
            "points",
            "strands",
        ):
            self.reject("revised", key, value=0)
        for k in ("hair_intersections", "arm_self", "two_arms", "shirt_and_coat"):
            record = self.full["previous"]["hair_intersections"][:1]
            self.reject("revised", k, value=record)
        for side in check.SIDES:
            self.reject("revised", "support", side, 77, value=[0, 0, 0])
            self.reject("revised", "support", side, 97, value=[0, float("nan"), 30])
            self.reject("revised", "support", side, value=[])
            self.reject("revised", "arms", side, value=["Arm"])

    def test_other_hand_and_all_notes_required(self):
        self.reject("paper", "cast", "Senior", ".L", "objects", value=7)
        self.reject("paper", "cast", "Bob", ".L", "after", value=[[71, "Arm", 1, 4]])
        self.reject("paper", "note_back_to_board_mm", 30, value=-3)
        self.reject("paper", "fall_contacts", 74, value=[0, 1])
        self.reject("paper", "drift_mm", 72, value=0)
        for key in ("root_mm", "right_mm", "outside_hand_mm", "outside_mm"):
            self.reject("paper", "movement", key, value=1)
        self.reject("paper", "movement", "peak_step_mm", value=137)
        self.reject("paper", "movement", "max_wrist_deg", value=46)
        for side in check.SIDES:
            self.reject("paper", "finger_gaps_mm", "revised", side, "99", value=[4, 4, 11, 3, 1])

    def test_returning_hand_and_both_sleeve_layers(self):
        self.reject("chest", "contacts", value=[[96, ".L", "Arm", "Blade", 8]])
        self.reject("chest", "forearm_faces", ".R", 70, value=0)
        self.reject("chest", "panels", value=[])
        for side in check.SIDES:
            for layer in ("lining", "outer"):
                self.reject("chest", "sections", side, layer, "cloth_before_skin", value=1)


if __name__ == "__main__":
    unittest.main()
