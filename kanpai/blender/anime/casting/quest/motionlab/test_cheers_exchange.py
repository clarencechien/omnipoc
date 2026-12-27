"""Regression checks for the new table cameras, eye rigs and matched smile samples."""

from copy import deepcopy
import json
import os
from pathlib import Path
import unittest

import numpy as np

import cheers_gaze as gaze
import cheers_sight as sight
import cheers_blocking as stage
import cheers_lens as lens
from cheers_exchange_edit import validate_eyes
from cheers_motion import take
from izakaya_lens import features
from joints import rotvec, zr

WORK = os.getenv("KANPAI_TAKE")
HERE = Path(__file__).resolve().parent


class Review(unittest.TestCase):
    def test_two_people_per_cut_on_the_original_clock(self):
        self.assertEqual(
            [sight.shot(n) for n, _, _ in gaze.SHOTS],
            [(31, 59)] * 2 + [(60, 80)] * 2 + [(81, 106)] * 2,
        )
        self.assertEqual(gaze.COUNT, 152)
        self.assertEqual(set(gaze.TILES), {n for n, _, _ in gaze.SHOTS})

    def test_cut_counts_only_the_performers_open_eyes(self):
        f = np.arange(1, 147)
        left = np.zeros(len(f))
        right = left.copy()
        left[64:68] = 0.49
        right[67:72] = 0.32
        here = sight.onscreen("Bob", dict(close_l=left, close_r=right), f)
        self.assertEqual(f[here].tolist(), list(range(60, 65)) + list(range(73, 81)))

    def test_comparison_does_not_follow_the_face(self):
        rows = [
            dict(eye=(x, 0.29), mouth=(x, 0.39), crown=(x, 0.11)) for x in (0.245, 0.302, 0.341)
        ]
        x, y, w, h = gaze.crop(rows)
        self.assertEqual((x % 2, y % 2, w, h), (0, 0, 400, 400))
        np.testing.assert_array_equal(gaze.crop(rows[::-1]), [x, y, w, h])
        for row in rows:
            for u, v in row.values():
                self.assertTrue(x < 1280 * u < x + w and y < 720 * v < y + h)
        for bad in [(np.nan, 0.12), (0.82, 0.4), (0.35, 1.1)]:
            with self.assertRaises(ValueError):
                gaze.crop(rows + [dict(rows[0], crown=bad)])

    def test_checked_crops_and_titles(self):
        if not gaze.FONT.exists():
            self.skipTest("No Noto CJK font in this environment")
        data = {}
        next_frame = 1
        for name, a, b in gaze.SHOTS:
            _, x, y = gaze.TILES[name]
            data[name] = dict(
                clip=[next_frame, next_frame + b - a],
                source=[a, b],
                design=[512 * x, 512 * y, 512, 512],
                table=[312, 26, 400, 400],
                exchange=[352, 4, 400, 400],
            )
            next_frame += b - a + 1
        graph = gaze.layout(data)
        self.assertIn("concat=n=6", graph)
        self.assertEqual(graph.count("trim=start_frame=30:end_frame=59"), 4)
        for key, bad in (
            ("table", [933, 32, 400, 400]),
            ("exchange", [14, 364, 400, 400]),
            ("source", [30, 58]),
            ("clip", [2, 30]),
            ("design", [0, 0, 512, 512]),
        ):
            edit = deepcopy(data)
            edit["Junior"][key] = bad
            with self.assertRaises(ValueError):
                gaze.layout(edit)


class Stereo(unittest.TestCase):
    def test_inverse_sclera_and_gaze(self):
        rng = np.random.default_rng(139)
        q = rng.uniform([-0.44, -0.28], [0.44, 0.28], (387, 2))
        for actor in sight.ORBITS:
            for side in (-1, 1):
                d = sight.deform(sight.direction(q), actor, side)
                restored = sight.angles(sight.deform(d, actor, side, inverse=True))
                np.testing.assert_allclose(q, restored, atol=1e-10)

    def test_unknown_side_rejected(self):
        with self.assertRaises(ValueError):
            sight.deform(np.ones((1, 3)), "Pony", 0)

    def test_two_rays_meet_one_point_on_moving_face(self):
        count = 65
        u = np.linspace(0, 1, count)
        R = zr(1.2 * u - 0.6)
        center = np.stack([0.08 * u, -0.075 * u, 0.053 * u], axis=1)
        for name, (c, *_) in sight.ORBITS.items():
            origins = {s: center + s * c * R[:, :, 0] for s in (-1, 1)}
            eyes = dict(basis=R, origins=origins)
            focus = center - R[:, :, 1] * (1.3 - 0.89 * u[:, None]) + 0.03 * R[:, :, 2]
            pairs = []
            for s in (-1, 1):
                q = sight.solve(eyes, focus, name, s)
                v = sight.ray(eyes, q, name, s)
                distance = np.linalg.norm(focus - origins[s], axis=1)
                np.testing.assert_allclose(focus, origins[s] + v * distance[:, None], atol=1e-9)
                pairs.append(v)
            self.assertTrue(np.all(np.diff(sight.miss(*pairs)) > 0))

    def test_response_is_not_a_unison_blink(self):
        t = np.arange(1, 147)
        for a, b in stage.PAIRS:
            first = sight.phases(a, t)
            other = sight.phases(b, t)
            self.assertFalse(np.allclose(first[1], other[1]))
            for row in first + other:
                self.assertTrue(np.all((0 <= row) & (row <= 1)))

    def test_camera_restores_original_after_exception(self):
        before = stage.path
        with self.assertRaises(RuntimeError), lens.dialogue():
            self.assertIs(stage.path, lens.path)
            raise RuntimeError()
        self.assertIs(stage.path, before)

    def test_wide_shots_are_locked(self):
        for f in (1, 17, 30, 107, 119, 146):
            a, b = lens.path(f), lens.original(f)
            for x, y in zip(a, b):
                np.testing.assert_array_equal(x, y)

    def test_cameras_do_not_jump_on_a_shutter_sample(self):
        for i in range(1, 147):
            a = lens.path(i - 0.175)
            b = lens.path(i + 0.175)
            self.assertLess(np.linalg.norm(a[0] - b[0]), 0.023)
            self.assertLess(np.linalg.norm(a[1] - b[1]), 0.017)
            self.assertLess(abs(a[2] - b[2]), 0.045)
            self.assertEqual(a[3], b[3])


@unittest.skipUnless(WORK, "Set KANPAI_TAKE to the motion folder")
class BakedFocus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = sight.base.company(WORK, take)
        cls.now = sight.exchange(deepcopy(cls.old))

    def test_rig_changes_stop_above_collar(self):
        for n, t in self.now.items():
            old = self.old[n]
            t.check()
            for k, r in old.D.items():
                if k not in ("Neck", "Skull"):
                    np.testing.assert_array_equal(r, t.D[k])
            for k, v in old.props.items():
                np.testing.assert_array_equal(v, t.props[k])
            for k in ("jaw", "press", "close_l", "close_r"):
                np.testing.assert_array_equal(old.controls[k], t.controls[k])

    def test_meet_and_release_are_both_measured(self):
        for t in self.now.values():
            a = t.table_gaze
            focus = a["focus"]
            self.assertGreaterEqual(focus["count"], 4)
            self.assertLess(focus["final_deg"], focus["initial_deg"])
            self.assertLess(focus["rim_deg"], focus["initial_rim_deg"])
            self.assertLess(a["max_head_step_deg"], 6)
            self.assertLess(a["max_step_deg"], 9)
            for j, k, limit in (
                ("Chest", "Neck", 32),
                ("Neck", "Skull", 41),
                ("Chest", "Skull", 66),
            ):
                d = t.R[k] @ np.swapaxes(t.R[j], 1, 2)
                angle = np.max(np.rad2deg(np.linalg.norm(rotvec(d), axis=1)))
                self.assertLess(angle, limit, (t.who, j, k, angle))

    def test_new_moving_lens_keeps_the_fingers_and_forehead(self):
        with lens.dialogue():
            for n, source in self.now.items():
                t = deepcopy(source)
                t.world[:] = stage.world(n)
                marks = features(t)
                for f in range(1, 147):
                    subjects = stage.view(f)[3]
                    if n not in subjects:
                        continue
                    xy = stage.project_features(marks, f)
                    for k in ("crown", "eye", "mouth", "handle", "wrist", "cup"):
                        x, y = xy[k]
                        self.assertTrue(0.02 < x < 0.98 and 0.01 < y < 0.85, (n, f, k, x, y))
                    if len(subjects) == 2:
                        ray = stage.path(f)[0] - marks["eye"][f - 1]
                        facing = -(stage.world(n)[:3, :3] @ t.R["Skull"][f - 1])[:, 1]
                        delta = sight.angles(ray)[0] - sight.angles(facing)[0]
                        self.assertLess(abs(np.rad2deg(delta)), 68, (n, f))


class Evidence(unittest.TestCase):
    def test_missing_actor(self):
        with self.assertRaises(ValueError):
            validate_eyes({})

    def test_invalid_eye_measurements(self):
        proof = HERE / "cheers-exchange-clearance.json"
        if proof.exists():
            original = json.loads(proof.read_bytes())["eyes"]
        else:
            original = {}
            for n in stage.MARKS:
                cue = sight.base.ATTENTION[n][0]
                contact = dict(
                    tests=584,
                    frames={k: [] for k in ("Sclera.L", "Sclera.R", "Limbus.L", "Limbus.R")},
                )
                common = dict(
                    contact=contact,
                    readback=292,
                    open_eyes=8,
                    rim_eyes=16,
                    origin_max_mm=0.001,
                    solve_max_deg=0.001,
                    world_step_max_deg=9.0,
                )
                focus = dict(
                    count=4,
                    frames=list(range(cue - 24, cue - 20)),
                    initial_deg=17.0,
                    final_deg=3.0,
                    initial_rim_deg=5.0,
                    rim_deg=2.0,
                )
                first, _ = sight.shot(n)
                cut = dict(frames=list(range(first, first + 4)), rays=8)
                original[n] = dict(
                    attention=dict(cue=cue, range=[cue - 6, cue + 1], focus=focus),
                    surface=dict(relaxed_lip_gap_mm=0.2),
                    prior_axes=dict(
                        **common,
                        cut=dict(**cut, mean_deg=13.0, peak_deg=21.0),
                        partner_deg=17.0,
                        rim_deg=5.0
                    ),
                    axes=dict(
                        **common,
                        cut=dict(**cut, mean_deg=1.0, peak_deg=3.0),
                        partner_deg=3.0,
                        rim_deg=2.0,
                        dental_tests=146,
                        dental_hits=[]
                    ),
                )
        validate_eyes(original)
        for slot in ("Sclera.R", "Limbus.L"):
            copy = deepcopy(original)
            copy["Bob"]["axes"]["contact"]["frames"][slot] = [69]
            with self.assertRaises(ValueError, msg=slot):
                validate_eyes(copy)
        for key, value in (
            ("frames", [21, 22]),
            ("rays", 0),
            ("mean_deg", float("nan")),
            ("peak_deg", 23.0),
        ):
            copy = deepcopy(original)
            copy["Bob"]["axes"]["cut"][key] = value
            with self.assertRaises(ValueError, msg=key):
                validate_eyes(copy)
        for obj, k, value in (
            ("axes", "dental_hits", [[1, 4]]),
            ("axes", "readback", 291),
            ("prior_axes", "rim_deg", 0.0),
            ("axes", "origin_max_mm", 0.01),
            ("axes", "partner_deg", float("nan")),
            ("axes", "open_eyes", 0),
        ):
            copy = deepcopy(original)
            copy["Pony"][obj][k] = value
            with self.assertRaises(ValueError, msg=k):
                validate_eyes(copy)


if __name__ == "__main__":
    unittest.main()
