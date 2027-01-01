"""Retain the original rig and cuff as the cloth bends in the two greetings."""

import unittest
from types import SimpleNamespace
from pathlib import Path
import json
import copy
import numpy as np

import sweep_wave_check as check
import sweep_wave as wave
import sweep_dart as dart


class RaisedSleeveTests(unittest.TestCase):
    def test_loft_keeps_the_shirt_and_cuff_ends_at_full_twist(self):
        phi = np.linspace(0, 2 * np.pi, 120, endpoint=False)
        r = 0.045
        top = np.column_stack([np.full(120, -0.112), r * np.cos(phi), r * np.sin(phi)])
        cuff = np.column_stack(
            [-0.033 * np.cos(phi + 0.32), np.full(120, 0.055), 0.033 * np.sin(phi + 0.32)]
        )
        rings = np.stack([top, cuff])
        rest = rings.copy()
        bones = np.array([[-0.225, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.208, 0.0]])
        for who in wave.CAST:
            loft = dart.loft(rings, bones, who)
            self.assertTrue(np.isfinite(loft).all())
            self.assertEqual(loft.shape, (77 - dart.START, len(phi), 3))
            np.testing.assert_allclose(loft[[0, -1]], rest, atol=1.0e-7)
            self.assertGreater(np.linalg.norm(np.diff(loft, axis=0), axis=-1).min(), 0.00012)
        np.testing.assert_array_equal(rings, rest)

    def test_only_the_two_empty_left_hands(self):
        for k, name in [("21", "Bob"), ("19", "Junior")]:
            self.assertIsNone(wave.adjust(SimpleNamespace(shot=k, who=name)))
        with self.assertRaises(ValueError):
            wave.adjust(SimpleNamespace(shot="19", who="Pony", props={".L": object()}))

    def test_no_wrist_swelling_or_elbow_drift(self):
        for who in wave.CAST:
            for axis in np.eye(3):
                p = np.roll(axis, 1) * 0.021
                elbow = np.array([1.2, -0.4, 0.8])
                wrist = elbow + 0.208 * axis
                xyz = elbow + np.linspace(0.0, 1.2, 121)[:, None] * (wrist - elbow) + p
                delta = wave.pad(xyz, elbow, wrist, who)
                np.testing.assert_allclose(delta[:18], 0.0, atol=1.0e-7)
                np.testing.assert_allclose(delta[95:], 0.0, atol=1.0e-7)
                np.testing.assert_allclose(delta @ axis, 0.0, atol=1.0e-7)
                self.assertGreater(np.linalg.norm(delta[52]), 0.003)
                self.assertLess(np.linalg.norm(delta[52]), 0.007)
        with self.assertRaises(ValueError):
            wave.pad(xyz, elbow, wrist, "Lead")

    def test_wave_thumb_in_the_lens_and_in_the_rig(self):
        import sweep_thumb_check as thumb

        def read(stem):
            return json.loads(
                Path(__file__).with_name("kanpai-sweep-" + stem + ".json").read_bytes()
            )

        d = read("thumb")
        rig = read("rig")
        self.assertIn("116", thumb.require(d, rig))
        for who, (lo, hi) in check.CUTS.items():
            before, after = thumb.check(d)[who]["unseen"]
            self.assertGreater(before, 0)
            self.assertEqual(after, 0)
            for tick, col, val in [(116, 1, 1), (lo, 2, 0), (hi, 4, 1), (1, 4, 9), (lo, 0, lo - 1)]:
                bad = copy.deepcopy(d)
                bad["actors"][who]["current"][tick - 1][col] = val
                with self.assertRaises(ValueError):
                    thumb.require(bad, rig)
            alt = copy.deepcopy(rig)
            alt["19"]["actors"][who]["wave_thumb"]["drift_mm"] = 0.5
            with self.assertRaises(ValueError):
                thumb.require(d, alt)

    def test_require_both_contacts_on_the_edit_clock(self):
        actor = SimpleNamespace(wave_pad=wave.REVISION)
        self.assertEqual(wave.confirm(dict(Bob=actor, Pony=actor)), wave.REVISION)
        with self.assertRaises(ValueError):
            wave.confirm(dict(Bob=actor))
        take = dict(wave_ticks=list(range(1, 117)), settings=[dict(wave=wave.REVISION)])
        data = json.loads(Path(__file__).with_name("kanpai-sweep-wave.json").read_bytes())
        self.assertTrue(check.require(take, data))
        info = check.check(data)
        for who in wave.CAST:
            self.assertGreater(info[who]["min_gap"], 0.4)
            old, new = info[who]["diameters"]
            self.assertGreater(new, old + 4)
        for i, c, x in [
            (1, 8, 29),
            (116, 8, 1),
            (97, 9, -0.1),
            (29, 1, [0, 0, 0, 0, 3]),
            (31, 2, -0.1),
            (44, 6, 53),
            (45, 8, 1),
            (53, 0, 52),
        ]:
            bad = copy.deepcopy(data)
            bad["actors"]["Bob"]["current"][i - 1][c] = x
            with self.assertRaises(ValueError):
                check.check(bad)
        bad = copy.deepcopy(data)
        bad["actors"]["Pony"]["control"][53][8] = 0
        with self.assertRaises(ValueError):
            check.check(bad)
        with self.assertRaises(ValueError):
            check.require(dict(take, settings=take["settings"] + [{}]), data)
        with self.assertRaises(ValueError):
            check.require(dict(take, wave_ticks=list(range(29, 74))), data)
        take["wave_ticks"].remove(54)
        with self.assertRaises(ValueError):
            check.require(take, data)
