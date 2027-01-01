"""Check the second watch cue, including the first and last cut frames."""

import copy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

import numpy as np
import sweep_dial as cue
import sweep_dial_check as check


class WatchCueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        here = Path(__file__).parent
        cls.report = json.loads((here / "kanpai-sweep-dial.json").read_bytes())
        cls.rig = json.loads((here / "kanpai-sweep-rig.json").read_bytes())
        cls.settings = dict(dial_cue=cls.rig["28b"]["actors"]["Lead"]["dial_cue"])

    def test_replayed_take(self):
        data = self.report
        message = check.require({"settings": [self.settings]}, data, self.rig)
        self.assertIn("第 69 格", message)
        self.assertGreater(data["control"][69 - check.START][4], 70)
        self.assertLess(data["current"][68][4], 5)
        self.assertGreater(data["control"][56 - check.START][2], 60)
        self.assertGreater(data["control"][56 - check.START][5], 0)

    def test_fail_closed_on_partial_replace(self):
        for stale in ({}, {"dial_cue": dict(self.settings["dial_cue"], revision="pilot")}):
            with self.assertRaises(ValueError):
                check.require({"settings": [self.settings, stale]}, self.report, self.rig)
        out = copy.deepcopy(self.report)
        out["current"].pop(0)
        with self.assertRaises(ValueError):
            check.validate(out)

    def test_lowering_the_arm_clears_the_edge_and_the_opposite_sleeve(self):
        import sweep_dial_exit as lower

        data = json.loads(Path(__file__).with_name("kanpai-sweep-lower.json").read_bytes())
        self.assertIn("84", lower.require(data))
        self.assertGreater(data["revised"][83][1], 20)
        for field, value in ((1, -0.001), (2, 0), (4, 1), (5, 2), (6, 1)):
            broken = copy.deepcopy(data)
            broken["revised"][83][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                lower.require(broken)
        data["pilot"][0][1] = 0.1
        with self.assertRaises(ValueError):
            lower.require(data)

    def test_separate_camera_from_contact(self):
        for tick, col, bad in (
            (check.START, 5, 1),
            (check.END, 5, None),
            (69, 4, 5.0),
            (70, 3, 76),
            (71, 6, 1.0),
            (59, 7, 612),
            (62, 8, 17),
            (81, 5, 10),
            (116, 1, [0, 0, 1, 0]),
            (1, 1, [0, 0, 0, 1]),
            (94, 2, float("nan")),
        ):
            report = copy.deepcopy(self.report)
            report["current"][tick - 1][col] = bad
            with self.subTest(tick=tick), self.assertRaises(ValueError):
                check.validate(report)

    def test_keep_actor_and_grip_when_the_free_hand_moves(self):
        import sweep_audit as audit

        baseline = {("watch", s): np.zeros((116, 17, 3)) for s in (".L", ".R")}
        final = copy.deepcopy(baseline)
        final["watch", ".R"][65, 7, 1] = 0.21
        result = audit.watch_offset(baseline, final)
        self.assertEqual((result["tick"], result["max_repose_mm"]), (66, 210.0))
        for side, idx in ((".L", 65), (".R", 0), (".R", 107)):
            bad = copy.deepcopy(final)
            bad["watch", side][idx, 1, 0] = 0.0002
            with self.subTest(side=side, frame=idx + 1), self.assertRaises(ValueError):
                audit.watch_offset(baseline, bad)
        report = copy.deepcopy(self.rig)
        report["28b"]["actors"]["Lead"]["dial_offset"]["watch_drift_mm"] = 0.3
        with self.assertRaises(ValueError):
            check.require({"settings": [self.settings]}, self.report, report)

    def test_move_relative_to_body(self):
        body = np.eye(4)
        body[:3, 3] = [1, 2, 3]
        watch = np.eye(4)
        watch[1, 3] = 0.26
        take = SimpleNamespace(world=body[None], watch=(body @ watch)[None])
        np.testing.assert_allclose(cue.pin(take), [[0.0, 0.26, cue.MINUTE_PIN]])

    def test_do_not_steer_a_second_actor_or_a_prop(self):
        self.assertIsNone(cue.cue(SimpleNamespace(shot="12", who="Lead")))
        self.assertIsNone(cue.cue(SimpleNamespace(shot="28b", who="Junior")))
        with self.assertRaises(ValueError):
            cue.cue(SimpleNamespace(shot="28b", who="Lead", watch=True, props={".R": object()}))
