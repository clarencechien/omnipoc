"""Scene- and release-specific regressions for the walking takes."""

import contextlib
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

import numpy as np

import stride_camera
import stride_group
import stride_stage
import stride_take
import stride_departure
from apply_take import load, source_digest
from motion_guide import source

M = Path(__file__).resolve().parent
LIVE = bool(os.getenv("KANPAI_TAKE") and os.getenv("KANPAI_GAIT_EXAMPLES"))


def data(name):
    return json.loads((M / name).read_bytes())


class Context(unittest.TestCase):
    def test_orthogonal_view(self):
        cam = (np.array([0.0, -3.0, 1.0]), np.array([0.0, 0.0, 1.0]), 36, 6, 12.0)
        lifted = stride_camera.project(
            cam, np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 1.3], [0.3, 0.0, 1.0]])
        )
        np.testing.assert_allclose(lifted, [[640.0, 372.0], [640.0, 244.0], [768.0, 372.0]])

    def test_camera_holds_then_matches_end(self):
        face = np.array([0.0, 0.0, 1.5])
        motion = [stride_camera.track(face, i) for i in range(1, 117)]
        focal = np.array([k[2] for k in motion])
        self.assertTrue(np.all(np.diff(focal) >= 0))
        self.assertEqual(len(set(focal[:55])), 1)
        self.assertLess(focal[59], 39.0)
        for i in (112, 116):
            for a, b in zip(
                motion[i - 1], stride_camera.track(face, i, original=True), strict=True
            ):
                np.testing.assert_allclose(a, b)

    def test_corrected_footwear_against_original(self):
        a, b = [data(f"stride-shoes-{s}.json") for s in ("before", "after")]
        self.assertEqual(a["objects"], b["objects"])
        self.assertEqual(a["checks"], b["checks"])
        self.assertEqual(a["checks"], 86400)
        self.assertEqual(a["intersecting_frames"], [35, 36, 37, 48, 49, 59, 60, 61, 71, 72])
        self.assertEqual(a["intersecting_frames"], [r["frame"] for r in a["hits"]])
        self.assertTrue(
            any(
                "Shoe upper" in v[0] and "Shoe upper" in v[1]
                for x in a["hits"]
                if x["frame"] == 60
                for v in x["pairs"]
            )
        )
        self.assertFalse(b["hits"])
        self.assertFalse(b["intersecting_frames"])

    def test_handle_frame(self):
        d = data("stride-handle-23.json")
        self.assertEqual(d["pose"], stride_stage.POSE)
        self.assertEqual(d["samples"], 4 * (stride_stage.COUNT - 1) + 1)
        self.assertGreaterEqual(d["reference_vertices"], 4)
        self.assertLess(d["quarter_frame"]["axial_drift_mm"]["max"], 0.25)
        self.assertLess(d["quarter_frame"]["radial_change_mm"]["max"], 0.7)
        self.assertLess(abs(d["control_20mm"] - 20), 0.25)

    def test_relative_turn_preserves_time(self):
        eye0, goal0, *_ = stride_departure.camera(0.0)
        eye1, goal1, *_ = stride_departure.camera(1.0)
        for t in np.linspace(0, 1, 72):
            eye, goal, lens, fstop, focus = stride_departure.camera(t)
            np.testing.assert_allclose(eye, eye0 + t * (eye1 - eye0))
            np.testing.assert_allclose(goal, goal0 + t * (goal1 - goal0))
            np.testing.assert_allclose(focus - goal, [0, 0, 0.386])
            self.assertGreater(lens, 29.0)
            self.assertAlmostEqual(fstop, 6.041)


@unittest.skipUnless(LIVE, "Run with the original bakes and gait-motion examples")
class Reproduce(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = Path(os.environ["KANPAI_TAKE"])
        cls.examples = Path(os.environ["KANPAI_GAIT_EXAMPLES"])

    def test_river(self):
        with tempfile.TemporaryDirectory() as raw, contextlib.redirect_stdout(io.StringIO()):
            root = Path(raw)
            d = stride_take.bake(self.work, self.examples, root)
            self.assertEqual(d["pose"], stride_stage.POSE)
            self.assertEqual(d["after"]["shared_frames"], [11, 21, 31, 40, 50, 60])
            self.assertEqual(d["after"]["flight"], 0)
            self.assertEqual(d["before"]["double"], 0)
            self.assertEqual(d["framing"]["before"]["cropped"], list(range(49, 61)))
            self.assertFalse(d["framing"]["after"]["cropped"])
            self.assertGreaterEqual(d["framing"]["after"]["bottom_margin_px"], 45)
            self.assertEqual(d["max_upper_joint_change_mm"], 0)
            ref = load(source(self.work, "23", "Lead"), self.work)
            shot = load(source(self.work, "23", "Lead"), root)
            with np.load(self.work / "soles.npz") as z:
                soles = dict(z)
            for k in shot.parents:
                np.testing.assert_array_equal(ref.R[k][64:], shot.R[k][64:])
            wrong = load(source(self.work, "23", "Lead"), self.work / "layers")
            with self.assertRaisesRegex(ValueError, "hybrid"):
                stride_take.compare(shot, wrong, soles)
            shifted = deepcopy(shot)
            shifted.case[10, 0, 3] += 0.02
            with self.assertRaisesRegex(ValueError, "briefcase"):
                stride_take.compare(shifted, ref, soles)

    def test_group(self):
        with tempfile.TemporaryDirectory() as raw, contextlib.redirect_stdout(io.StringIO()):
            root = Path(raw)
            result = stride_group.bake(self.work, self.examples, root)["actors"]
            self.assertEqual(sum(len(r["added"]) for r in result.values()), 21)
            self.assertEqual(sum(len(r["landings"]) for r in result.values()), 29)
            self.assertEqual(
                stride_stage.fingerprint({k: v["pose"] for k, v in result.items()}),
                stride_departure.SIGNATURE,
            )
            checks = data("stride-shoes-after.json")["poses"]
            for n, d in result.items():
                self.assertEqual(d["after"]["flight"], 0)
                self.assertLessEqual(
                    d["after"]["shin_accel_p95"], d["before"]["shin_accel_p95"] + 0.02
                )
                self.assertLess(max(d["max_shift_mm"].values()), 15)
                self.assertTrue(set(d["landings"]) <= set(d["after"]["double"]))
                np.testing.assert_allclose(
                    d["lane_offset_mm"], [-100, -120, 0] if n == "Pony" else [0, 0, 0]
                )
                if n in checks:
                    self.assertEqual(checks[n], d["pose"])
                ref = load(source(self.work, "30a", n), root / "release")
                approved = data("walk-contacts.json")["final_takes"]["30a-" + n]["take"]
                self.assertEqual(source_digest(ref), approved)
                self.assertEqual(d["source"], approved)
                t = load(source(self.work, "30a", n), root)
                for part in ["Skull", "Chest", "Wrist.R", "Wrist.L", "Pelvis"]:
                    delta = (t.world_at(part) - ref.world_at(part)) * 1000
                    np.testing.assert_allclose(
                        delta, np.broadcast_to(d["lane_offset_mm"], delta.shape), atol=1e-6
                    )


if __name__ == "__main__":
    unittest.main()
