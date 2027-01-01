"""Free fingers, wrists and actual beer glass geometry in shot 21."""

import unittest
from types import SimpleNamespace
from copy import deepcopy
from pathlib import Path
import json
import numpy as np

import sweep_gesture as gesture
import sweep_tankard as mug
from score import LENGTH


class Unloaded(unittest.TestCase):
    def test_seven_empty_hands_only(self):
        hands = {(who, s) for who, held in mug.CARRY.items() for s in (".L", ".R") if s != held}
        self.assertEqual(set(gesture.PHRASE), hands | {("Host", ".R"), ("Host", ".L")})
        t = SimpleNamespace(shot="11")
        gesture.play(t)
        self.assertFalse(hasattr(t, "finger_release"))
        with self.assertRaises(ValueError):
            gesture.play(SimpleNamespace(shot="21", who="Lead", props={".L": True}))
        with self.assertRaises(ValueError):
            gesture.play(SimpleNamespace(shot="21", who="Host", props={}, finger_release={}))

    def test_pulses_do_not_snap_or_duplicate_the_neighbouring_palm(self):
        frames = np.arange(1, LENGTH["21"] + 1)
        curves = []
        for who, side in gesture.PHRASE:
            curve = gesture.turn(who, side, frames)
            self.assertEqual(curve.shape, (225, 4))
            self.assertTrue(np.isfinite(curve).all())
            self.assertLess(np.max(abs(np.diff(curve, axis=0))), 2.2)
            self.assertGreater(np.max(np.ptp(curve, axis=0)), 2)
            self.assertFalse(any(np.allclose(curve, q) for q in curves))
            curves.append(curve)
        self.assertLess(gesture.turn("Lead", ".L", 124)[0], 0)
        self.assertTrue(np.all(gesture.turn("Junior", ".L", 124) > 0))

    def test_neither_extra_load_nor_extra_extension_past_soft_limits(self):
        pose = np.broadcast_to([11.0, 44.0, 146.0, 180.0], (32, 4))
        close = gesture.ease("Pony", pose, np.ones_like(pose) * 60.0)
        self.assertTrue(np.all(close[:, 2:] <= 0))
        self.assertTrue(np.all(close[:, :2] > 0))
        open_ = gesture.ease("Lead", pose, -np.ones_like(pose) * 60.0)
        self.assertTrue(np.all(open_[:, 0] == 0))
        self.assertTrue(np.all(open_[:, 1:] < 0))

    def test_elbow_continues_to_follow_the_rebound(self):
        d = np.linspace(35, 134, 1000)
        result = gesture.landing_angle(d)
        self.assertTrue(np.all((0 < result) & (result <= d)))
        self.assertLess(np.max(d[d < 75] - result[d < 75]), 0.02)
        self.assertLess(result[-1], 110)
        self.assertTrue(np.all(np.diff(result) > 0))
        self.assertLess(np.max(abs(np.diff(result, n=2))), 0.0005)

    def test_assembler_uses_all_samples(self):
        p = np.arange(35).reshape(-1, 5)
        self.assertEqual(mug.distances(p), [[i, i + 15, i + 30] for i in range(5)])
        for bad in (p[:, :4], -p, p + np.nan):
            with self.assertRaises(ValueError):
                mug.distances(bad)
        self.assertEqual(
            sum(len(mug.layer_names(k)) for k in mug.CARRY) * len(mug.PARTS) * LENGTH["21"], 86625
        )


class GlassReport(unittest.TestCase):
    def test_clap_contact_counts_are_distinct_from_bilateral_collisions(self):
        from sweep_claps import closest, check, describe

        self.assertEqual(closest([[1, 6], [2, 1], [3, 4], [9, 1.5], [10, 1.6]]), [[2, 1], [9, 1.5]])
        for trial in (
            [[3, 0], [3, 0]],
            [[4, 11], [2, 9]],
            [[7, float("nan")]],
            [[0, 2]],
            [[2, 20.1]],
        ):
            with self.assertRaises(ValueError):
                closest(trial)
        data = json.loads(Path(__file__).with_name("kanpai-sweep-claps.json").read_bytes())
        self.assertEqual(check(data), 3223)
        self.assertIn("6,446", describe(data))
        for altered in (
            dict(overlap=[[56, 2]]),
            dict(intersections=[1]),
            dict(near_mm=[]),
            dict(peaks=[[209, 0.0]]),
            dict(frames=289),
        ):
            example = deepcopy(data)
            example["27"]["Pony"].update(altered)
            with self.assertRaises(ValueError):
                check(example)

    def test_neighbouring_sleeves_and_prop_in_the_same_camera_clock(self):
        from sweep_flanks import check

        data = json.loads(Path(__file__).with_name("kanpai-sweep-flanks.json").read_bytes())
        self.assertEqual(check(data), 33075)
        for who in data:
            for bad in (
                dict(arms=[".R", ".R"]),
                dict(overlap=[[42, "Arm", "Arm", 1]]),
                dict(outer_near_mm=[[30, -1]]),
                dict(outer_near_mm=[[30, 0.3], [20, 0.1]]),
                dict(tests=1),
                dict(ticks=[1, 224]),
            ):
                record = deepcopy(data)
                record[who].update(bad)
                with self.assertRaises(ValueError):
                    check(record)
        data["Junior"]["layers"][0].pop()
        with self.assertRaises(ValueError):
            check(data)

    def test_the_tray_host_and_unloaded_hands_are_required(self):
        from sweep_coverage import raised_glasses

        root = Path(__file__).parent
        hands, cups = [
            json.loads((root / f"kanpai-sweep-{k}.json").read_bytes()) for k in ("hands", "tankard")
        ]
        self.assertIn("86,625", raised_glasses(hands, cups))
        damaged = deepcopy(hands)
        damaged["21"]["Senior"]["intersections"] = [62]
        with self.assertRaises(ValueError):
            raised_glasses(damaged, cups)
        hands["21"].pop("Host")
        with self.assertRaises(ValueError):
            raised_glasses(hands, cups)

    def test_grip_side_motion_sampling_and_actual_component_names(self):
        file = Path(__file__).with_name("kanpai-sweep-tankard.json")
        report = json.loads(file.read_bytes())
        self.assertEqual(mug.check(report), 86625)
        for change in (
            {"tag": ".R"},
            {"frames": 224},
            {"ticks": [2, 225]},
            {"overlap": [[27, ".L", "Rim | rolled", 1]]},
            {"tests": 0},
            {"layers": ["bogus"] + report["actors"]["Senior"]["layers"][1:]},
        ):
            bad = deepcopy(report)
            bad["actors"]["Senior"].update(change)
            with self.assertRaises(ValueError):
                mug.check(bad)
        for invalid in (float("nan"), -1, 1000):
            bad = deepcopy(report)
            bad["actors"]["Bob"]["upper_mm"]["glass"][0][0] = invalid
            with self.assertRaises(ValueError):
                mug.check(bad)
        bad = deepcopy(report)
        bad["parts"] = list(set(bad["parts"]))
        with self.assertRaises(ValueError):
            mug.check(bad)
