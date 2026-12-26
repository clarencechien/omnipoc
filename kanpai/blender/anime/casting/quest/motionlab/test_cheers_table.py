"""Regressions for the paired glass approaches, timing and physical floor marks."""

from copy import deepcopy
from itertools import product
import json
import os
from pathlib import Path
import unittest

import numpy as np

from cheers_table_edit import check_samples, check_sources
from cheers_cuff import check_measurements
from cut_motion import digest
import cheers_blocking as plan
from cheers_motion import take
from cheers_shell import separation
from handpose import post_size, STEIN_RADIUS
from izakaya_lens import ALL, features
from joints import point, zr
from slosh import solve

WORK = os.getenv("KANPAI_TAKE")


class ShellTests(unittest.TestCase):
    def test_parallel_faces_do_not_need_matching_vertices(self):
        x = np.array(list(product([-1, 1], repeat=3)), float)
        y = x * [0.4, 0.19, 0.8] + [0.07, 0.04, 1.8038]
        r = zr(0.37)
        for a, b in [(x, y), (y, x), (x @ r, y @ r)]:
            lo, hi = separation(a, b)
            self.assertLessEqual(lo, 0.003801)
            self.assertGreaterEqual(hi, 0.003799)
            self.assertLess(hi - lo, 1.1e-6)

    def test_close_rolled_edges_and_a_real_overlap(self):
        r = 0.0557
        phi = np.linspace(0, np.pi * 2, 96, endpoint=False)
        rings = np.stack([r * np.cos(phi), r * np.sin(phi), phi * 0], axis=-1)
        cup = np.concatenate([rings + [0, 0, 0.09], rings - [0, 0, 0.09]])
        for expected in [0.000008, 0.0023, 0.0, -0.023]:
            delta = np.array([2 * r + expected, 0, 0.054])
            lo, hi = separation(cup, cup + delta)
            self.assertAlmostEqual(lo, max(expected, 0), places=5)
            self.assertLess(hi - lo, 1.1e-6)

    def test_repeated_points_do_not_manufacture_a_gap(self):
        p = np.zeros((6, 3))
        self.assertEqual(separation(p, p), (0.0, 0.0))
        self.assertEqual(separation(p, p + [0, 3, 4]), (5.0, 5.0))
        with self.assertRaises(ValueError):
            separation(p[:0], p)
        with self.assertRaises(ValueError):
            separation(p, p + np.nan)


class FloorTests(unittest.TestCase):
    def test_rigid_yaw_only(self):
        self.assertEqual(set(plan.MARKS), set(ALL))
        self.assertCountEqual([name for pair in plan.PAIRS for name in pair], ALL)
        for n in ALL:
            m = plan.world(n)
            np.testing.assert_allclose(m[2:], np.eye(4)[2:])
            np.testing.assert_allclose(m[:3, :3].T @ m[:3, :3], np.eye(3), atol=1e-12)
            self.assertAlmostEqual(np.linalg.det(m[:3, :3]), 1.0)

    def test_no_cross_cut_exposure_or_hidden_neighbours(self):
        frames = []
        for name, low, high, subjects in plan.CUTS:
            for i in range(low, high + 1):
                frames.append(i)
                for offset in [-0.481, 0, 0.481]:
                    t = i + offset
                    self.assertEqual(plan.view(t)[0], name)
                    self.assertEqual(plan.mark(t)[3], ALL)
                    eye, at, focal, stop = plan.path(t)
                    np.testing.assert_allclose(plan.project(t, at), [0.5, 0.5], atol=1e-9)
                    self.assertGreater(focal, 25)
                    self.assertGreater(stop, 2)
                    with self.assertRaises(ValueError):
                        plan.project(t, eye)
                self.assertLess(
                    np.linalg.norm(plan.path(i - 0.481)[0] - plan.path(i + 0.481)[0]),
                    0.06,
                )
        self.assertEqual(frames, list(range(1, 147)))
        with self.assertRaises(ValueError):
            plan.view(147)

    @unittest.skipUnless(WORK, "Set KANPAI_TAKE to the performance work folder")
    def test_floor_change_preserves_glass_tilt_and_visible_gesture(self):
        for name in ALL:
            t = take(Path(WORK), name)
            (tag,) = t.props
            r, h, span = post_size(name)
            centre = np.array([1 if tag == ".R" else -1, 0, 0]) * (span + STEIN_RADIUS) * 0.001
            depth = (2 * max(89, h + 21.2) - 39) * 0.001
            tilt = solve(t, tag, centre, 0.051, depth)
            before = features(t)
            delta = plan.world(name) @ np.linalg.inv(t.world[0])
            t.world = np.broadcast_to(plan.world(name), t.world.shape).copy()
            np.testing.assert_allclose(solve(t, tag, centre, 0.051, depth), tilt, atol=1e-8)
            marks = features(t)
            for key in before:
                np.testing.assert_allclose(marks[key], point(delta, before[key]), atol=1e-8)
            for i in range(1, 147):
                if name not in plan.view(i)[3]:
                    continue
                q = plan.project_features(marks, i)
                for key in ("crown", "eye", "mouth", "wrist", "handle", "cup"):
                    x, y = q[key]
                    self.assertTrue(0.02 < x < 0.98 and 0.01 < y < 0.85, (i, name, key, x, y))

    @unittest.skipUnless(WORK, "Set KANPAI_TAKE to the performance work folder")
    def test_table_edge_leaves_space_on_the_release(self):
        # First rehearsal caught the Senior's free little fingernail on the
        # rear board. Fast skeletal preflight, followed by the mesh audit.
        from cheers_supper import SIZE, TABLE

        half = np.array([*SIZE, 0.05]) * 0.5
        centre = np.array(TABLE) - [0, 0, half[2]]
        for name in ALL:
            t = take(Path(WORK), name)
            tips = np.stack([t.at(k, 1) for k in t.R if k.startswith("Finger.")], axis=1)
            v = np.abs(point(plan.world(name), tips) - centre) - half
            gap = np.linalg.norm(np.maximum(v, 0), axis=-1).min()
            self.assertGreater(gap, 0.025, name)

    @unittest.skipUnless(WORK, "Set KANPAI_TAKE to the performance work folder")
    def test_retarget_only_the_pupils(self):
        from cheers_eyeline import attend, targets

        cast = {n: take(Path(WORK), n) for n in ALL}
        marks = {n: targets(t) for n, t in cast.items()}
        for a, b in plan.PAIRS:
            for n, partner in ((a, b), (b, a)):
                t = cast[n]
                original = deepcopy(t.controls)
                poses = deepcopy(t.props)
                attend(t, marks[n], marks[partner])
                self.assertEqual(set(t.controls), set(original))
                for key, values in original.items():
                    if key in ("look_x", "look_up"):
                        np.testing.assert_array_equal(t.controls[key][[0, -1]], values[[0, -1]])
                    else:
                        np.testing.assert_array_equal(t.controls[key], values)
                for key, matrix in poses.items():
                    np.testing.assert_array_equal(t.props[key], matrix)
                gaze = t.table_gaze
                self.assertIn(n, plan.view(gaze["cue"])[-1])
                self.assertLess(gaze["after_deg"], gaze["before_deg"])
                self.assertLess(gaze["max_step_deg"], 9.0)

    @unittest.skipUnless(WORK, "Set KANPAI_TAKE to the performance work folder")
    def test_heads_follow_eyes_without_sliding_the_cups(self):
        from cheers_eyeline import company

        actors = company(WORK, take)
        for name, t in actors.items():
            original = take(Path(WORK), name)
            for bone in t.D:
                if bone in ("Neck", "Skull"):
                    self.assertGreater(np.abs(t.D[bone] - original.D[bone]).max(), 0.015)
                    np.testing.assert_allclose(
                        t.D[bone][[0, -1]], original.D[bone][[0, -1]], atol=1.0e-7
                    )
                else:
                    np.testing.assert_array_equal(t.D[bone], original.D[bone])
            for k, m in t.props.items():
                np.testing.assert_array_equal(m, original.props[k])
            for other in set(t.controls) - {"look_x", "look_up"}:
                np.testing.assert_array_equal(t.controls[other], original.controls[other])
            g = t.table_gaze
            self.assertLess(g["after_deg"], g["pupils_only_deg"])
            self.assertLess(g["pupils_only_deg"], g["before_deg"])
            self.assertLess(g["max_head_step_deg"], 6)
            self.assertLess(g["max_step_deg"], 9)
            t.world[:] = plan.world(name)
            for k, p in features(t).items():
                if k not in ("eye", "mouth", "crown", "wrist", "cup", "handle"):
                    continue
                for i, sample in enumerate(p, 1):
                    if name in plan.view(i)[3]:
                        x, y = plan.project(i, sample)
                        self.assertTrue(0.02 < x < 0.98 and 0.01 < y < 0.85, (name, i, k, x, y))


class CuffTests(unittest.TestCase):
    def test_gather_is_continuous_on_both_sides_of_seam(self):
        from cheers_cuff import intake

        left, right = [intake(s, 72) for s in (1, -1)]
        self.assertGreater(np.abs(left - right).max(), 2.0)
        for arc in (left, right):
            self.assertTrue(np.isfinite(arc).all())
            self.assertGreater(arc.min(), 0)
            self.assertLess(arc.max(), 26)
            self.assertLess(np.abs(arc - np.roll(arc, 1)).max(), 2.1)
            self.assertLess(np.abs(np.roll(arc, -1) - 2 * arc + np.roll(arc, 1)).max(), 0.34)

    def test_back_of_sleeve_retains_its_shoulders_and_straight_grain(self):
        from cheers_cuff import cut

        axis = np.array([0.001768, -0.001768, -0.001768])
        for sign in (-1, 1):
            p = np.linspace(-np.pi, np.pi, 72, endpoint=False)[None]
            v = np.linspace(265, 445, 50)[:, None]
            q = np.stack(
                np.broadcast_arrays(
                    sign * (164.34 + 0.338 * (v - 395) + 39 * np.sin(p)),
                    44 * np.cos(p),
                    v - 0.338 * 39 * np.sin(p),
                ),
                axis=-1,
            )
            original = q.copy()
            fitted = cut(q, sign, axis)
            np.testing.assert_array_equal(original, q)
            np.testing.assert_array_equal(q[:19], fitted[:19])
            removed = np.linalg.norm((fitted - q) * axis, axis=-1)
            self.assertGreater(removed.max(), 0.02)
            self.assertLess(removed.max(), 0.029)
            warp = sign * 0.338 * fitted[..., 0] + fitted[..., 2]
            self.assertGreater(np.diff(warp, axis=0).min(), 3.7)
        with self.assertRaises(ValueError):
            cut(q[:, :40], 1, axis)


class ProofTests(unittest.TestCase):
    @staticmethod
    def proof():
        closest = {}
        rows = []
        for pair, f in zip(plan.PAIRS, [56, 64, 97]):
            closest["/".join(pair)] = dict(frame=f, offset=0.0, interval_mm=[2.0, 2.0001])
        for i in range(1, 147):
            for offset in [-0.175, 0, 0.175]:
                intervals = {
                    k: v["interval_mm"] if v["frame"] == i and not offset else [42.0, 42.0001]
                    for k, v in closest.items()
                }
                rows.append(dict(frame=i, offset=offset, glass_hull_mm=intervals))
        return dict(shutter=126.0, closest=closest, samples=rows)

    def test_finish_requires_all_shutter_samples(self):
        p = self.proof()
        self.assertEqual(check_samples(p), p["closest"])
        for issue in ("missing", "order", "separation", "reused"):
            q = deepcopy(p)
            rows = q["samples"]
            if issue == "missing":
                rows.pop()
            if issue == "order":
                rows[20]["offset"] = 0.0
            if issue == "separation":
                rows[2]["glass_hull_mm"]["Bob/Senior"] = [0.0, 0.004]
            if issue == "reused":
                q["closest"]["Pony/Host"]["frame"] = 92
            with self.assertRaises(ValueError):
                check_samples(q)


class TableArchive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m = Path(__file__).resolve().parent
        cls.report = json.loads((m / "cheers-table-clearance.json").read_bytes())
        cls.fit = json.loads((m / "cheers-sleeves.json").read_bytes())
        cls.spec = {
            k: cls.report[k]
            for k in ("blender", "width", "passes", "set_sha256", "shutter", "motion", "pads")
        }
        cls.spec["scripts"] = {
            k: v
            for k, v in cls.report["scripts"].items()
            if k not in ("cheers_shell.py", "cheers_clearance.py")
        }

    def test_recorded_family_of_six(self):
        check_sources(self.spec, self.report)
        contacts = check_samples(self.report)
        self.assertEqual(self.report["shutter"], 126)
        self.assertEqual(self.report["passes"], 10)
        self.assertEqual(self.report["width"], 1280)
        self.assertEqual([contacts["/".join(p)]["frame"] for p in plan.PAIRS], [56, 64, 97])
        for item in contacts.values():
            self.assertGreater(item["interval_mm"][0], 1.0)
            self.assertLess(item["interval_mm"][1], 2.0)
        self.assertEqual(set(self.report["hands"]), set(ALL))
        actors = self.report["costumes"].values()
        self.assertEqual(
            sum(phase["surface"]["samples"] for a in actors for phase in a.values()), 2628
        )

    def test_recorded_fit_uses_same_grip_and_pattern(self):
        check_measurements(self.fit)
        self.assertEqual(
            self.fit["script_sha256"], digest(Path(__file__).with_name("cheers_cuff.py"))
        )
        self.assertEqual(self.fit["pads_sha256"], self.spec["pads"]["Host"])

    def test_missing_wrist_stale_lining_and_known_table_hit_are_rejected(self):
        for mode in ("hand", "lining", "table", "cue"):
            with self.subTest(mode=mode):
                data = deepcopy(self.report)
                if mode == "hand":
                    data["hands"]["Host"]["max_delta_mm"] = 1.0
                elif mode == "lining":
                    data["costumes"]["Pony"]["open"]["surface"]["sheet_intersections"][
                        "jacket"
                    ] = [1]
                elif mode == "table":
                    data["intersections"].append([146, 0.0, "Senior", "table", []])
                else:
                    data["eyes"]["Senior"]["attention"]["max_head_step_deg"] = 8
                with self.assertRaises(ValueError):
                    check_sources(self.spec, data)


if __name__ == "__main__":
    unittest.main()
