"""Offline tests. KANPAI_TAKE enables the tests that need local work files."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
from scipy.spatial.transform import Rotation

from motion_guide import B, CAST, Mapping, source
from apply_take import load, options, save, source_digest
from balance import second, transpose_second
from rgb_check import camera, neutral_ids, positions, recover, sampling
from rgb_motion import GEM, REV, framing
from rgb_review import audit, pack
from clap_camera import calibration
from clap_score import fingertips, timing
from wrist_ik import solve as solve_wrists, shoulders, joint_pair
from leg_labels import consistent_sides
from tailoring import cap_delta, round_rings
from cut_motion import SPP, inspect as inspect_clip, lyrics_for_edit, music, replay
from clap_movie import schedule
from match_cuts import clock, timeline, offline
from beat_check import HZ, attacks, relative
from applause import BIRTHDAY_BEATS, rhythm
from score import LENGTH, BOUNDS
from soma_bridge import SOMA_NAMES, decode, encode, fk, pin, skeleton
from joints import T
from gnm_arms import section, substitute
from wrist_review import area
from rgb_feet import counts, ground_track
from fabric_panel import footprint
from motion_layers import audit as audit_layers, compose, motion


class Comparison(unittest.TestCase):
    def test_clip_rejects_inherited_chapters(self):
        for extra, chapters in [(["data"], []), ([], [{"end_time": "48.000"}]), (["video"], [])]:
            payload = json.dumps(
                {"streams": [{"codec_type": s} for s in ["video", *extra]], "chapters": chapters}
            )
            with patch("cut_motion.subprocess.check_output", return_value=payload):
                with self.assertRaisesRegex(ValueError, "chapters or tracks"):
                    inspect_clip("clap.mp4", 1600, 1000, 229, audio=False)

    def test_shot_clock(self):
        takes = timeline(SPP)
        self.assertEqual([t["first"] for t in takes], [0, 116, 406])
        self.assertEqual(takes[-1]["first"] + takes[-1]["frames"], 478)
        self.assertEqual([len(t["claps"]) for t in takes], [0, 11, 0])
        self.assertEqual(clock(takes[1]["source"] + takes[1]["claps"][0] - 1), "02:30:06")
        self.assertEqual(clock(25 * 60 - 1), "00:59:24")
        for take in takes:
            self.assertTrue(all(1 <= f <= take["frames"] for f, _ in take["points"]))
        self.assertEqual(timeline(["27"])[0]["first"], 0)
        for order in [[], ["27", "27"], ["30a", "23"], ["08"]]:
            with self.assertRaises(ValueError):
                timeline(order)

    def test_viewer_requires_matched_movie(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "review.mp4"
            src.write_bytes(b"test")
            data = dict(
                sha256=hashlib.sha256(b"test").hexdigest(),
                fps=25,
                frames=116,
                timeline=timeline(["23"]),
                y_offsets=[64, 848],
                size=[1280, 720],
            )
            src.with_suffix(".json").write_text(json.dumps(data))
            dest = src.with_suffix(".html")
            offline(src, dest)
            page = dest.read_text()
            self.assertIn('type="application/octet-stream">dGVzdA==</script>', page)
            self.assertNotIn("__TAKES__", page)
            src.write_bytes(b"wrong")
            with self.assertRaises(ValueError):
                offline(src, src.with_name("bad.html"))


class ExportedWalks(unittest.TestCase):
    def test_checked_walks_match_the_animation(self):
        folder = Path(__file__).resolve().parent
        checks = json.loads((folder / "walk-contacts.json").read_text())
        screen = json.loads((folder / "on-screen.json").read_text())["takes"]
        layered = json.loads((folder / "motion-layers.json").read_text())["takes"]
        hybrid = json.loads((folder / "bvh-check.json").read_text())
        self.assertEqual(checks["frames_checked_in_final"], 116 + 5 * 72)
        self.assertEqual(set(checks["final_takes"]), set(layered))
        self.assertEqual(set(screen), set(layered))
        count = 0
        for key, row in checks["final_takes"].items():
            variant = hybrid if key == "23-Lead" else layered
            self.assertEqual(row["take"], variant[key]["take"])
            self.assertFalse(row["hits"])
            self.assertEqual(row["checks"], row["frames"] * (2 * len(row["surfaces"]) - 1))
            count += row["checks"]
            for name in ("wrists", "ankles"):
                self.assertEqual(screen[key]["wrist_filter_only"][name]["max_px"], 0)
        self.assertEqual(checks["pairs_checked_in_final"], count)
        self.assertEqual(checks["alternate_23"]["take"], layered["23-Lead"]["take"])
        self.assertFalse(checks["alternate_23"]["hits"])
        before = checks["before"]["hits"]["Arm.L / Coat forepart.L"]
        self.assertEqual([f for f, n in before if n > 0], [62, 63, 64, 65])

    def test_bvh_packages(self):
        folder = Path(__file__).resolve().parent
        layered = json.loads((folder / "motion-layers.json").read_text())["takes"]
        expected = {shot + "-" + who for shot in CAST for who in CAST[shot]}
        for name in ("bvh", "layers"):
            with self.subTest(name=name), ZipFile(folder / ("kanpai-walk-" + name + ".zip")) as z:
                self.assertIsNone(z.testzip())
                report = json.loads(z.read("blender-check.json"))
                self.assertEqual(set(report), expected)
                self.assertEqual(json.loads(z.read("23-case.json"))["fps"], 25)
                self.assertEqual("分層版" in z.read("README.md").decode(), name == "layers")
                for key, v in report.items():
                    file = z.read(key + ".bvh")
                    self.assertEqual(hashlib.sha256(file).hexdigest(), v["sha256"])
                    self.assertEqual(v["bones"], 51)
                    self.assertEqual(v["frames"], LENGTH[key.split("-")[0]])
                    self.assertEqual(v["take"] == layered[key]["take"], name == "layers")
                    for label in (
                        "max_position_difference_mm",
                        "max_fingertip_difference_mm",
                        "max_rotation_difference_deg",
                        "max_wrist_rotation_difference_deg",
                    ):
                        self.assertLess(v[label], 0.01)


class MaterialControl(unittest.TestCase):
    def test_luma_coverage(self):
        a = np.array([0, 3, 8, 255, 202, 17], dtype=np.uint8)[:, None].repeat(3, axis=1)
        b = np.array([0, 0, 0, 255, 210, 19], dtype=np.uint8)[:, None].repeat(3, axis=1)
        self.assertEqual(footprint(a, b), {"at_least_3": 3, "at_least_8": 2})
        self.assertEqual(footprint(a, b), footprint(b, a))

    def test_same_shot(self):
        render = ["work", "23", "--frames", "30", "96", "--samples", "18"]
        self.assertEqual(options(render), (False, True, render))
        self.assertEqual(options(render + ["--treatment"]), (True, True, render))
        control = render + ["--out", "work/stock/23"]
        self.assertEqual(
            options(control + ["--treatment", "--stock-materials"]), (True, False, control)
        )

    def test_separate_outputs(self):
        a = ["work", "23", "--treatment", "--stock-materials"]
        for other in (
            [],
            ["--out", "work/frames/23"],
            ["--out=work/frames"],
            ["--out", "else", "--out", "work/frames/23"],
        ):
            with self.assertRaises(ValueError):
                options(a + other)
        with self.assertRaises(ValueError):
            options(["work", "23", "--stock-materials"])


class FootCues(unittest.TestCase):
    def test_stationary_alternating_feet(self):
        # L is quiet for the first step, R for the last, and the middle
        # interval uses a linearly interpolated velocity.
        feet = np.zeros((4, 4, 3))
        feet[:, 0, 0] = [0.0, -0.06, 0.18, 0.25]
        feet[:, 3, 0] = [0.04, 0.14, 0.27, 0.17]
        logits = -np.ones((4, 4))
        logits[0, 0] = logits[2, 3] = 5.0
        path, valid = ground_track(feet, logits)
        np.testing.assert_allclose(path[:, 0], [0, 0.06, 0.14, 0.24])
        np.testing.assert_array_equal(valid, [True, False, True])
        np.testing.assert_allclose(path[:, 1], 0)
        with self.assertRaisesRegex(ValueError, "No usable"):
            ground_track(feet, -np.ones_like(logits))
        with self.assertRaisesRegex(ValueError, "Nonfinite"):
            ground_track(feet, np.full_like(logits, np.nan))

    def test_separate_missed_and_spurious(self):
        actual = np.array([1, 0, 0, 1, 1], bool)
        proposed = np.array([1, 0, 1, 0, 0], bool)
        c = counts(proposed, actual)
        self.assertEqual((c["false_positive"], c["missed"]), (1, 2))
        self.assertEqual(c["precision"], 0.5)
        self.assertEqual(c["recall"], 0.33333)
        self.assertIsNone(counts(proposed & False, actual)["precision"])


class ArmStudy(unittest.TestCase):
    def test_oblique_section(self):
        xy = np.array([[-1, -2], [1, -2], [1, 2], [-1, 2]]) * 0.01
        points = np.column_stack([np.tile(xy, (2, 1)), np.repeat([-0.03, 0.03], 4)])
        triangles = np.array(
            [
                tri
                for i in range(4)
                for j in [(i + 1) % 4]
                for tri in [(i, j, i + 4), (i + 4, j, j + 4)]
            ]
        )
        matrix = Rotation.from_rotvec([0.3, -0.2, 1.3]).as_matrix()
        center = np.array([0.24, -0.72, 1.18])
        v = points @ matrix.T + center
        value, outline = section(v, triangles, center, matrix[:, 2], contour=True)
        self.assertAlmostEqual(value, 8e-4)
        self.assertAlmostEqual(area(outline), value)
        with self.assertRaisesRegex(ValueError, "Open"):
            section(v, triangles[:-1], center, matrix[:, 2])
        # Two closed contours at once would give an ambiguous area.
        with self.assertRaisesRegex(ValueError, "Extra"):
            section(
                np.vstack([v, v + 0.035 * matrix[:, 0]]),
                np.vstack([triangles, triangles + len(v)]),
                center,
                matrix[:, 2],
            )

    def test_swap_arms_without_moving_shoulders(self):
        arms = {
            side: dict(
                shoulder_elbow_wrist_m=[[[s * 0.15, 0, 1], [s * 0.15, 0, 0.8], [s * 0.05, 0, 0.8]]]
            )
            for side, s in [("L", 1), ("R", -1)]
        }
        profile = dict(Lead=dict(height_m=1.8, cast_mm=[300, 200, 100]))
        obs = dict(who="Lead", shot="27", impacts=[125], arms=arms)
        changed = substitute(obs, 1.8, np.array([0.32, 0.20, 0.13]), profile)
        self.assertEqual(changed["mean_single_wrist_shift_mm"], 30)
        self.assertEqual(changed["mean_abs_spacing_change_mm"], 60)
        self.assertEqual(changed["swapped_wrist_spacing_mm"], [40])
        profile["Lead"]["cast_mm"][-1] = 110
        with self.assertRaisesRegex(ValueError, "Mismatched"):
            substitute(obs, 1.8, np.array([0.32, 0.20, 0.13]), profile)


class Contract(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(872)
        self.rest = rng.normal(size=(30, 3))
        self.rot = Rotation.random(240, random_state=rng).as_matrix().reshape(8, 30, 3, 3)
        self.root = rng.normal(size=(8, 3))
        self.pos = fk(self.rest, self.root, self.rot)

    def test_onnx_features_round_trip(self):
        for tokens in (6, 11, 16):
            feed, origin, yaw = encode(self.pos, self.rot, tokens)
            self.assertEqual(feed["local_poses"].shape, (1, 8, 267))
            mask = feed["allowed_pred_num_tokens"]
            self.assertEqual(mask.dtype, np.int32)
            self.assertEqual(mask.sum(), 1)
            self.assertEqual(mask.argmax(), tokens - 6)
            np.testing.assert_array_equal(
                feed["has_local_root_values"][0], [1, 1, 1, 0, 1, 1, 1, 0]
            )
            features = np.zeros((8, 366))
            features[:, :5] = feed["global_root_values"][0]
            features[:, 5:272] = feed["local_poses"][0]
            features[:, -4:] = [-0.2, 0.0, 0.5, 1.01]
            p, r, contacts = decode(features, origin, yaw)
            np.testing.assert_allclose(p, self.root, atol=5e-7)
            np.testing.assert_allclose(r, self.rot, atol=5e-7)
            np.testing.assert_array_equal(contacts[0], [0.0, 0.0, 0.5, 1.0])

    def test_refuse_invalid_inputs(self):
        for tokens in (5, 17):
            with self.assertRaises(ValueError):
                encode(self.pos, self.rot, tokens)
        for invalid in (np.zeros((9, 365)), np.zeros((9, 366)), np.full((9, 366), np.nan)):
            with self.assertRaises(ValueError):
                decode(invalid, np.zeros(3), np.eye(3))

    def test_end_constraints(self):
        root = np.repeat(self.root[[3]], 18, axis=0)
        rotation = np.repeat(self.rot[[3]], 18, axis=0)
        pin(root, rotation, self.root[[2, 4]], self.rot[[2, 4]])
        np.testing.assert_allclose(root[[0, -1]], self.root[[2, 4]], atol=1e-10)
        np.testing.assert_allclose(rotation[[0, -1]], self.rot[[2, 4]], atol=1e-9)
        np.testing.assert_allclose(rotation[9], self.rot[3], atol=1e-9)

    def test_smoothness_gradient(self):
        x, y = self.root, self.root[2:]
        self.assertAlmostEqual(np.vdot(second(x), y), np.vdot(x, transpose_second(y)))

    def test_clocks_and_crops(self):
        for n, count, fixed in [(116, 139, False), (50, 60, True)]:
            _, boxes, k = framing(count, fixed)
            index = sampling(n, count)
            self.assertEqual(len(index), n)
            self.assertEqual(k[0, 2], 512 if fixed else 320)
            original_frame = np.floor((np.arange(count) + 0.5) * 25 / 30).astype(int)
            np.testing.assert_array_equal(boxes[index][original_frame], boxes)
            self.assertEqual(index[:5].tolist(), [0, 1, 2, 4, 5])
        with self.assertRaises(ValueError):
            framing(139, True)

    def test_birthday_dolly(self):
        index = np.floor((np.arange(48) + 0.5) * 25 / 30).astype(int)
        pos, rotation, k, box = calibration(index)
        np.testing.assert_allclose(
            rotation @ T(rotation), np.broadcast_to(np.eye(3), rotation.shape), atol=1.0e-11
        )
        self.assertGreater(k[-1, 0, 0], k[0, 0, 0])
        np.testing.assert_allclose(box[sampling(40, 48)][index], box)
        centre = np.einsum("nij,nj->ni", k @ rotation, [0.0, 0.622, 1.166] - pos)
        projected = centre[:, :2] / centre[:, 2:]
        np.testing.assert_allclose(
            projected, np.broadcast_to([640.0, 360.0], projected.shape), atol=1.0e-10
        )
        with self.assertRaises(ValueError):
            calibration(np.array([40]))

    def test_timing_of_wrist_minima(self):
        original = 100.0 + 60 * np.cos((np.arange(40) - 2.0) * np.pi / 5.0)
        delayed = np.roll(original, 2)
        detail = timing(original, delayed, "mm")
        self.assertEqual([m["offset_frames"] for m in detail["minima"]], [2, 2, 2, 2])
        # The fourth delayed minimum is on the very last frame. Its
        # reopening is invisible, so it is only a window minimum.
        self.assertEqual([m["local_minimum"] for m in detail["minima"]], [True, True, True, False])
        flat = timing(original, np.ones_like(original), "mm")
        self.assertEqual(flat["estimated_local_minima"], [])
        self.assertFalse(any(m["local_minimum"] for m in flat["minima"]))

    def test_clap_crop_is_display_only(self):
        xy = np.zeros((2, 6, 2))
        xy[:] = [625, 350]
        xyz = np.arange(36).reshape(2, 6, 3) / 1024.0
        estimate = xyz + [1.0, 2.0, -1.0]
        estimate[:, 4, 0] += 0.06
        metrics = {
            "error_px": {"all": {"mean": 5.0}},
            "shoulder_centered_error_mm": {"all": {"mean": 10.0}},
        }
        arrays = dict(
            xy_truth=xy, xy_detected=xy + [3.0, 4.0], xyz_truth=xyz, xyz_estimated=estimate
        )
        row = pack("clap", "test", "27", 121, metrics, arrays, [])
        self.assertEqual(row["original"][0][0], [305.0, 350.0])
        self.assertEqual(xy[0, 0, 0], 625.0)
        self.assertEqual(row["e3"][1], [0.0, 0.0, 0.0, 0.0, 60.0, 0.0])
        metrics["error_px"]["all"]["mean"] = 4.9
        with self.assertRaisesRegex(ValueError, "disagree"):
            pack("clap", "test", "27", 121, metrics, arrays, [])

    def test_same_camera_and_input_at_all_stages(self):
        record = {"source_rgb_sha256": "a", "samples_30hz": 48}
        sample = dict(
            rgb_sha256="a",
            frames=48,
            code=GEM,
            weights=REV,
            fps=30,
            crop=[],
            intrinsics=[],
            device="cpu",
            torch="",
            batch=2,
            seconds=0.0,
            fields={},
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for stage in ("keypoints", "pose", "motion"):
                (root / f"{stage}.json").write_text(json.dumps(dict(sample, stage=stage)))
            self.assertIn("pose", audit(root, record)["conditions"])
            for field, value in [("intrinsics", [1]), ("rgb_sha256", "b"), ("frames", 40)]:
                (root / "motion.json").write_text(
                    json.dumps({**sample, "stage": "motion", field: value})
                )
                with self.assertRaises(ValueError):
                    audit(root, record)

    def test_leg_labels_track_crossings_without_sorting_x(self):
        n = 30
        t = np.linspace(-0.6, 0.6, n)
        person = np.full(n, 480.0)
        left = np.zeros((n, 2, 3))
        left[:, :, 0] = np.arange(n)[:, None] * 12 + np.sin(3 * t[:, None] + [0.1, -0.2]) * [
            48.0,
            88.0,
        ]
        left[:, :, 1] = [280.0, 405.0]
        left[:, :, 2] = 0.96
        right = left.copy()
        right[:, :, 0] = np.arange(n)[:, None] * 24 - left[:, :, 0]
        np.testing.assert_array_equal(consistent_sides(left, right, person), np.zeros(n, bool))
        for start, end in ((19, 30), (21, 24), (7, 8)):
            mask = np.zeros(n, bool)
            mask[start:end] = True
            a, b = left.copy(), right.copy()
            a[mask], b[mask] = right[mask], left[mask]
            np.testing.assert_array_equal(consistent_sides(a, b, person), mask)

    def test_tip_error_separates_wrist_shift(self):
        uv = np.zeros((40, 6, 2))
        tips = np.zeros((40, 2, 5, 2))
        detected = np.broadcast_to([3.0, 4.0, 1.0], (40, 6, 3))
        markers = np.broadcast_to([3.0, 4.0, 1.0], (40, 2, 5, 3))
        test = fingertips(uv, tips, detected, markers, np.arange(40) * 7)
        self.assertEqual(test["all"]["mean_px"], 5.0)
        self.assertEqual(test["all"]["wrist_aligned_mean_px"], 0.0)
        self.assertEqual(test["wrists_below_100mm"]["frame_count"], 15)
        with self.assertRaises(ValueError):
            fingertips(uv, tips, detected, markers[:, :, :4], np.arange(40) * 7)

    def test_wrist_ik_calibrated_rays(self):
        source = np.array(
            [
                [0.15, 0.0, 0.02],
                [-0.15, 0.0, -0.02],
                [0.18, 0.24, -0.07],
                [-0.18, 0.24, -0.1],
                [0.07, 0.06, -0.20],
                [-0.07, 0.06, -0.25],
            ]
        )
        pose = np.repeat(source[None], 10, axis=0)
        delta = np.tile([-0.078, 0.15, 2.35], (10, 1))
        delta[:, 2] -= np.arange(10) * 0.021
        K = np.repeat(np.array([[1712.0, 0, 640], [0, 1712.0, 360], [0, 0, 1]])[None], 10, axis=0)
        uvw = (pose + delta[:, None]) @ K.transpose(0, 2, 1)
        observed = uvw / uvw[..., 2:]
        predicted, position = solve_wrists(pose, observed, K)
        np.testing.assert_allclose(position, delta, atol=1.0e-11)
        np.testing.assert_allclose(predicted, pose, atol=1.0e-11)
        observed[:, 4:, 0] += 17.0
        moved, _ = solve_wrists(pose, observed, K)
        self.assertGreater(np.abs(moved[:, 4:] - pose[:, 4:]).max(), 0.015)
        for i in (0, 2):
            np.testing.assert_allclose(
                np.linalg.norm(moved[:, i : i + 2] - moved[:, i + 2 : i + 4], axis=2),
                np.linalg.norm(pose[:, i : i + 2] - pose[:, i + 2 : i + 4], axis=2),
                atol=1.0e-12,
            )
        observed[:, 1] = observed[:, 0]
        with self.assertRaisesRegex(ValueError, "overlap"):
            solve_wrists(pose, observed, K)

    def test_clavicle_and_reach_limits(self):
        pose = np.zeros((1, 6, 3))
        neutral = np.array([[[0.16, 0.0, 0], [-0.16, 0.0, 0]]])
        current = neutral @ Rotation.from_euler("z", 0.24).as_matrix()
        pose[:, :2] = current
        adjusted = shoulders(pose, current, neutral)
        np.testing.assert_allclose(
            adjusted[:, :2], neutral @ Rotation.from_euler("z", 0.12).as_matrix()
        )
        with self.assertRaises(ValueError):
            shoulders(pose, current, neutral * 0.93)
        s, e, w = np.array([[0.0, 0.0, 0.0], [0.2, 0.0, 0.0], [0.2, 0.3, 0.0]])
        a, b = joint_pair(s, e, w, e, np.array([0.12, 2.0, 0.0]))
        self.assertAlmostEqual(float(np.linalg.norm(a - s)), 0.2)
        self.assertAlmostEqual(float(np.linalg.norm(b - a)), 0.3)
        self.assertLess(float(np.linalg.norm(b - s)), 0.5)

    def test_sewn_cuff_and_shoulder(self):
        frames = 5
        rows = np.rint(np.linspace(0, 80, 26)) / 80
        cols = (np.rint(np.linspace(0, 68, 27)) % 68) / 68
        theta = 2 * np.pi * cols[None, :]
        radius = 0.05 + 0.024 * np.exp(-0.5 * ((rows[:, None] - 0.15) / 0.048) ** 2)
        template = np.stack(
            (
                radius * np.cos(theta),
                radius * np.sin(theta),
                -0.5 * rows[:, None] + np.zeros_like(theta),
            ),
            axis=-1,
        )
        origin = np.zeros((frames, 3))
        elbow = np.tile([0.0, 0.0, -0.25], (frames, 1))
        posed = np.broadcast_to(template, (frames, *template.shape))
        correction = cap_delta(posed, origin, elbow, rows, cols)
        np.testing.assert_allclose(correction[:, [0, -1]], 0.0, atol=1.0e-12)
        np.testing.assert_allclose(correction[:, :, 0], correction[:, :, -1], atol=1.0e-12)
        before = np.linalg.norm(posed[0, 4, 19, :2])
        after = np.linalg.norm((posed + correction)[0, 4, 19, :2])
        self.assertLess(after, before - 0.003)
        # A rotated or translated actor needs the same fitting in local space.
        mat = Rotation.from_euler("zy", [0.47, 1.3]).as_matrix()
        delta = cap_delta(posed @ mat + 0.9, origin + 0.9, elbow @ mat + 0.9, rows, cols)
        np.testing.assert_allclose(correction @ mat, delta, atol=2.0e-10)
        with self.assertRaises(ValueError):
            round_rings(posed[:, :, :-1], cols[:-1], 1.0)

    def test_replay_frame_clock(self):
        # Each input carries its own frame index in the luminance channel.
        for count, start, end, factor in ((109, 12, 52, 3), (116, 50, 116, 2)):
            pixels = subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-threads",
                    "1",
                    "-f",
                    "lavfi",
                    "-i",
                    f"nullsrc=s=4x4:r=25:d={count/25},format=gray,geq=lum='N'",
                    "-filter_complex_threads",
                    "1",
                    "-filter_complex",
                    "[0:v]" + replay(start, end, factor),
                    "-map",
                    "[out]",
                    "-threads",
                    "1",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "gray",
                    "-",
                ]
            )
            indices = list(pixels[::16])
            if count == 109:
                self.assertEqual([i + 109 for i in indices], schedule())
            else:
                self.assertEqual(
                    indices, list(range(116)) + np.repeat(np.arange(50, 116), 2).tolist()
                )
        with self.assertRaises(ValueError):
            replay(16, 8, 2)

    def test_personal_beat_marks(self):
        opening, receiving, _, _, events = rhythm(290, 2.284, 1.2, 0.92, BIRTHDAY_BEATS)
        np.testing.assert_array_equal(events + 1, [i for i in BIRTHDAY_BEATS if 1 <= i <= 290])
        np.testing.assert_array_equal(opening[events], 0.0)
        np.testing.assert_array_equal(receiving[events], 0.0)
        self.assertLess(opening[124:131].max(), opening[131:146].max())
        with self.assertRaises(ValueError):
            rhythm(290, 2.284, 1.2, 0.92, [1, 6, 300])
        with self.assertRaises(ValueError):
            rhythm(290, 2.284, 1.2, 0.92, [1, 80])

    def test_reference_audio_grid(self):
        # A pulse every 0.58 seconds, first attack exactly four seconds into the shot.
        y = np.zeros(HZ * 8)
        y[HZ * 4 :: 116] = 1.0
        peaks, delay, _ = attacks(y, BOUNDS["27"][0] / 25)
        self.assertAlmostEqual(delay, 0.58)
        np.testing.assert_allclose(peaks[:3], [101.0, 115.5, 130.0])
        self.assertEqual(relative([101, 116, 130], peaks)["peak_absolute_ms"], 20.0)
        with self.assertRaises(ValueError):
            attacks(np.zeros(400), 145.28)

    def test_lyrics_and_sound_at_edit(self):
        from burn_lyrics import typeset

        def stamp(frame):
            c = frame * 4
            return f"00:{c//6000:02}:{c//100%60:02},{(c%100)*10:03}"

        start, end = BOUNDS["23"]
        start27, _ = BOUNDS["27"]
        _, end30 = BOUNDS["30a"]
        sources = [
            (start - 1, start + 10),
            (end - 5, end + 8),
            (end + 10, end + 25),
            (start27 - 9, start27 + 3),
            (end30 - 7, end30 + 12),
        ]
        rows = [(stamp(a) + " --> " + stamp(b), "乾杯", "乾杯") for a, b in sources]
        _, windows = typeset(lyrics_for_edit(SPP, rows))
        total = sum(LENGTH[s] for s in SPP)
        self.assertEqual(windows, [(0, 10), (111, 116), (116, 119), (total - 7, total)])
        self.assertEqual(total, 478)
        self.assertIn("asplit=3", music(SPP))
        self.assertIn("concat=n=3", music(SPP))


@unittest.skipUnless(os.environ.get("KANPAI_TAKE"), "requires a populated work directory")
class Actor(unittest.TestCase):
    def setUp(self):
        self.work = Path(os.environ["KANPAI_TAKE"])
        self.t = source(self.work, "23", "Lead")

    def test_native77_camera_to_actor(self):
        # Construct exact camera-space rotations from the known 3D take.
        # This checks the coordinate convention independently of the estimator.
        t = self.t
        mapping = Mapping(t, skeleton(self.work / "joints.npy"))
        ids, parents = neutral_ids(self.work)
        _, r = mapping.guide()
        for fixed in (False, True):
            cv = camera(t, fixed)[0]
            world = cv @ t.world[0, :3, :3] @ B.T @ r
            native = np.zeros((t.F, 77, 3, 3))
            for j, name in enumerate(ids):
                if name in SOMA_NAMES:
                    native[:, j] = world[:, SOMA_NAMES.index(name)]
                else:
                    native[:, j] = native[:, parents[j]]
            local = native.copy()
            local[:, 1:] = T(native[:, parents[1:]]) @ native[:, 1:]
            axis = Rotation.from_matrix(local.reshape(-1, 3, 3)).as_rotvec().reshape(t.F, 77, 3)
            motion = dict(global_orient=axis[:, 0], body_pose=axis[:, 1:])
            reconstructed, _ = recover(self.work, t, fixed, motion, np.arange(t.F))
            extrinsics = np.broadcast_to(t.world[0, :3, :3].T @ cv.T, (t.F, 3, 3))
            dynamic, _ = recover(
                self.work, t, fixed, motion, np.arange(t.F), camera_to_actor=extrinsics
            )
            np.testing.assert_allclose(dynamic, reconstructed, atol=1.0e-12)
            # The 77-joint track has no separate forearm twist bone. Sharing
            # the elbow rotation across this nearly collinear split changes
            # only the wrist, by at most five micrometres in this take.
            delta = np.linalg.norm(reconstructed - positions(t), axis=-1)
            self.assertLess(delta[:, 4:6].max(), 5e-6)
            self.assertLess(np.delete(delta, (4, 5), axis=1).max(), 1e-10)

    def test_cached_motion_guard(self):
        t = self.t
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            save(t, folder, source_digest(t))
            before = positions(t)
            np.testing.assert_allclose(positions(load(t, folder)), before, atol=1e-7)
            t.world[0, 0, 3] += 0.001
            with self.assertRaisesRegex(ValueError, "Stale performance"):
                load(t, folder)

    def test_layered_walks(self):
        with np.load(self.work / "soles.npz") as data:
            soles = dict(data)
        for shot, cast in CAST.items():
            for who in cast:
                with self.subTest(shot=shot, who=who):
                    h = load(source(self.work, shot, who), self.work)
                    c = load(source(self.work, shot, who), self.work / "control")
                    old = source_digest(h)
                    layered = compose(c, h)
                    self.assertEqual(source_digest(h), old)
                    checks = audit_layers(c, h, layered)
                    if (shot, who) == ("30a", "Lead"):
                        before = compose(c, h, clearance=False)
                        swing = np.linalg.norm(layered.at("Wrist.L") - before.at("Wrist.L"), axis=1)
                        self.assertAlmostEqual(float(swing[:55].max()), 0.0, places=8)
                        self.assertGreater(swing[62], 0.015)
                        self.assertLess(swing.max(), 0.020)
                        self.assertLess(swing[-1], 1.0e-9)
                        np.testing.assert_allclose(layered.D["Wrist.R"], before.D["Wrist.R"])
                    else:
                        self.assertLess(checks["max_finger_endpoint_shift_mm"], 10)
                    self.assertLess(
                        motion(layered, soles)["free_wrist_p95"], motion(h, soles)["free_wrist_p95"]
                    )
                    for side in (".L", ".R"):
                        k = "Wrist" + side
                        np.testing.assert_allclose(
                            layered.R[k][[0, -1]], h.R[k][[0, -1]], atol=1e-7
                        )
                        np.testing.assert_allclose(
                            layered.D["Foot" + side], c.D["Foot" + side], atol=1e-7
                        )

    def test_all_bakes(self):
        for shot, roles in CAST.items():
            for who in roles:
                for base in (self.work, self.work / "control"):
                    t = load(source(self.work, shot, who), base)
                    self.assertEqual(t.F, 116 if shot == "23" else 72)
                    self.assertTrue(np.isfinite(positions(t)).all())
                    for key, parent in t.parents.items():
                        if parent:
                            np.testing.assert_allclose(t.joint(key), t.at(key), atol=1e-6)


if __name__ == "__main__":
    unittest.main()
