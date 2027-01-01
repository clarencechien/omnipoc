"""Regression tests for the frontal clinks, including the CPU visibility map."""

import ctypes as C
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import numpy as np

import sweep_collar as view
from sweep_table import classify
from sweep_shirt import left_yoke

HERE = Path(__file__).resolve().parent


class Clink(unittest.TestCase):
    def test_white_coat_excludes_the_two_inserts_only(self):
        from sweep_shirt import LAB_REVISION

        self.assertEqual(view.subjects("15"), ("Senior",))
        self.assertEqual(
            [i for i in range(1, 117) if not view.forward("15", i)], list(range(25, 74))
        )
        note = dict(checked=67, visible=67, review=[])
        take = dict(settings=[dict(doctor_yoke=LAB_REVISION)], collars={"Senior": note})
        self.assertIn("67", view.require_coat({"15": take}))
        note["review"].append([1, 0, 37])
        with self.assertRaises(ValueError):
            view.require_coat({"15": take})
        note["review"].clear()
        take["settings"].append({})
        with self.assertRaises(ValueError):
            view.require_coat({"15": take})

    def test_poplin_moves_with_the_lining_without_widening_the_neck(self):
        from sweep_shirt import lab_yoke

        pivot = np.array([0.0, 0.06, 0.89])
        cloth = (
            np.array(
                [
                    [0.194, -0.101, 0.148],
                    [-0.194, -0.101, 0.148],
                    [0.0, -0.11, 0.142],
                    [0.164, -0.055, 0.293],
                    [0.176, -0.08, 0.015],
                ]
            )
            + pivot
        )
        moved = lab_yoke(cloth, pivot)
        np.testing.assert_array_equal(moved[2:], cloth[2:])
        np.testing.assert_allclose(moved[:2, 0], [0.180, -0.180])
        self.assertTrue(np.all(moved[:2, 1] > cloth[:2, 1]))
        np.testing.assert_allclose(moved[:, 2], cloth[:, 2])

    def test_collar_skin_and_trim_travel_with_the_correct_layer(self):
        for shot in view.SHOTS:
            for who in view.MEN:
                for layer in ("Throat and collarbones", "Throat and collarbones.003"):
                    self.assertEqual(classify(layer, who, shot), "sternum")
                for part in ("Turn down collar.R", "Half Windsor", "Blade", "Double fold.007"):
                    self.assertEqual(classify(part, who, shot), "chest")
                for part in ("Lining | Shirt front.L | Junior", "Button stand", "Pearl button.002"):
                    self.assertEqual(classify(part, who, shot), "inside")
                self.assertIsNone(classify("Glass handle", who, shot))
        self.assertIsNone(classify("Throat and collarbones", "Lead", "11"))
        self.assertIsNone(classify("Throat and collarbones", "Senior", "27"))

    def test_collar_tip_tapers_under_the_lifted_shirt(self):
        from sweep_shirt import clavicle

        rings = np.tile(np.array([[-0.12, 0, 1.0], [0.036, 0.0, 1.0], [0.123, 0.0, 1.0]]), (61, 1))
        delta = (clavicle(rings, (61, 3)) - rings).reshape(61, 3, 3)
        np.testing.assert_array_equal(delta[:43], 0.0)
        np.testing.assert_array_equal(delta[:, :2], 0.0)
        np.testing.assert_allclose(delta[-1, 2], [-0.026, 0.013, 0.0])
        self.assertTrue(np.all(np.diff(delta[:, 2, 0]) <= 0))
        with self.assertRaises(ValueError):
            clavicle(rings, (60, 3))

    def test_sleeve_allowance_preserves_the_working_arm(self):
        from sweep_shirt import underlap

        a = np.arange(7)[:, None, None] * 0.004
        v = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 0.6, -0.8]])
        panel = a * v
        fold = underlap(panel)
        np.testing.assert_allclose(fold[0], -0.008 * v, atol=1.0e-8)
        np.testing.assert_array_equal(fold[4:], panel[4:])
        self.assertTrue(np.all(np.diff((fold * v).sum(axis=2), axis=0) > 0))
        with self.assertRaises(ValueError):
            underlap(0 * panel)

    def test_take_in_the_left_armhole_only(self):
        chest = np.array([0.0, -0.03, 0.935])
        points = chest + np.array(
            [
                [0.151, -0.030, 0.210],
                [-0.151, -0.030, 0.210],
                [0.043, -0.098, 0.19],
                [0.145, 0.140, 0.190],
                [0.143, 0, 0.014],
            ]
        )
        q = left_yoke(points, chest)
        np.testing.assert_allclose(q[0] - points[0], [-0.039, 0.030, -0.017], atol=1e-6)
        np.testing.assert_array_equal(q[1:], points[1:])

    def test_yoke_is_not_inverted(self):
        # Sample throughout all three ease regions, including the point where
        # the horizontal, vertical and depth gradients coincide.
        xyz = np.stack(
            np.meshgrid(
                np.linspace(0.041, 0.165, 28),
                np.linspace(-0.05, 0.156, 22),
                np.linspace(0.011, 0.178, 23),
            ),
            axis=-1,
        ).reshape(-1, 3)
        h = 1.0e-5
        columns = [
            (left_yoke(xyz + v, 0.0) - left_yoke(xyz - v, 0.0)) / (2 * h) for v in np.eye(3) * h
        ]
        self.assertGreater(np.linalg.det(np.stack(columns, axis=-1)).min(), 0.19)

    def test_open_v_and_closed_neck_are_inspected_differently(self):
        pixels = np.zeros((3, 4, 3), "f")
        pixels[0, 0] = [0.51, view.THROAT, 0.92]
        pixels[0, 1] = [0.49, view.THROAT, 0.995]
        pixels[1, 0] = [0.61, view.SHIRT, 0.022]
        pixels[1, 1] = [0.61, view.SHIRT, -0.027]
        pixels[2, 0] = [0.7, view.COVER, 1.0]
        self.assertEqual(
            view.count(pixels, "Junior"), dict(lower_neck=1, shirt_at_armhole=1, neck=2)
        )
        self.assertEqual(view.count(pixels, "Senior")["lower_neck"], 2)

    def test_seam_and_skin_reference_pairs(self):
        report = json.loads((HERE / "kanpai-sweep-collar.json").read_text())
        self.assertEqual(report["projection"], [1280, 720])
        self.assertEqual(report["skin_station"], view.END)
        for who in view.MEN:
            before, after = (report[who][s] for s in ("initial", "revised"))
            self.assertEqual([r["tick"] for r in before], [1, 17, 84])
            self.assertGreater(before[1]["lower_neck"], 0)
            for a, b in zip(before, after, strict=True):
                self.assertEqual(a["tick"], b["tick"])
                self.assertGreater(b["neck"], 0)
                self.assertGreater(b["table_min_mm"], 0)
                self.assertEqual(b["shirt_at_armhole"], 0)
                self.assertEqual(b["lower_neck"], 0)
        self.assertGreater(report["Junior"]["initial"][1]["shirt_at_armhole"], 0)
        first, final = [report["Junior"][k][1]["left_shoulder"] for k in ("initial", "revised")]
        self.assertEqual(first["x_px"], final["x_px"])
        for pose in [first, final]:
            grid = np.array(pose["x_px"])
            height = np.array(pose["y_px"])
            self.assertAlmostEqual(
                pose["rise_px"], max(height[grid <= 240]) - min(height[grid >= 252]), delta=0.02
            )
        self.assertGreater(first["rise_px"], final["rise_px"])
        seam = report["left_seam"]
        self.assertFalse(seam["secondary_relief"])
        self.assertEqual((seam["shot"], seam["actor"], seam["tick"]), ("11", "Junior", 31))
        self.assertEqual([r["mm"] for r in seam["samples"]], [0, 2, 4, 6, 8])
        area = [r["shirt_at_armhole"] for r in seam["samples"]]
        self.assertEqual(area[-1], 0)
        self.assertTrue(all(p > q for p, q in zip(area, area[1:])))

    def test_old_fitting_is_retained_but_not_resumed(self):
        from types import SimpleNamespace
        import sweep_render

        after = {"shot": "11", "index": 74, "threshold": 0.18}
        before = dict(after, index=73)
        receipt = {"frames": [before, after]}
        args = SimpleNamespace(shot="11", threshold=0.18)
        with self.assertRaisesRegex(ValueError, "collar inspection"):
            sweep_render.resumed(receipt, args)
        before["collar"] = {"Junior": {}}
        with self.assertRaisesRegex(ValueError, "collar inspection"):
            sweep_render.resumed(receipt, args)

    def test_edge_of_frame_rejects_the_shirt_under_the_neighbours_sleeve(self):
        from score import LENGTH

        takes = {}
        for shot in view.SIDE:
            self.assertEqual(view.subjects(shot), ("Junior",))
            rows = []
            for i in range(1, LENGTH[shot] + 1):
                row = {"shot": shot, "index": i}
                if shot != "28b" or not 28 <= i <= 53:
                    row["collar"] = dict(Junior=dict(lower_neck=0, shirt_at_armhole=0, neck=8))
                rows.append(row)
            takes[shot] = dict(collars=view.summary(rows))
            rows[0]["collar"]["Junior"]["shirt_at_armhole"] = 17
            spot = view.summary(rows)
            self.assertEqual(spot["Junior"]["review"], [[1, 0, 17]])
            with self.assertRaisesRegex(ValueError, "Check neckline"):
                view.checked_views({shot: dict(collars=spot)}, (shot,))
            del rows[-1]["collar"]
            with self.assertRaisesRegex(ValueError, "Missing collar"):
                view.summary(rows)
        self.assertIn("570", view.require_sides(takes))
        takes["28b"]["collars"]["Junior"]["checked"] -= 1
        with self.assertRaises(ValueError):
            view.require_sides(takes)

    def test_neighbour_has_a_positive_control_at_each_lens(self):
        from copy import deepcopy
        from sweep_neighbour import validate

        report = json.loads((HERE / "kanpai-sweep-neighbour.json").read_text())
        self.assertEqual(validate(report), 48)
        frame = next(r for r in report["shots"]["12"] if r["tick"] == 42)
        self.assertGreater(frame["first"]["shirt_at_armhole"], 0)
        self.assertEqual(frame["revised"]["shirt_at_armhole"], 0)
        invalid = deepcopy(report)
        invalid["shots"]["13"][3]["revised"]["lower_neck"] = 1
        with self.assertRaises(ValueError):
            validate(invalid)
        invalid = deepcopy(report)
        for row in invalid["shots"]["28c"]:
            row["first"]["shirt_at_armhole"] = 0
        with self.assertRaisesRegex(ValueError, "Could not detect"):
            validate(invalid)
        invalid = deepcopy(report)
        invalid["shots"]["28b"].pop(3)
        with self.assertRaisesRegex(ValueError, "Missing poses"):
            validate(invalid)

    def test_shoulder_with_the_arm_at_rest_preserves_the_shirt_height(self):
        p = np.array([[0.16, 0.00, 0.18], [-0.16, 0.00, 0.18], [0.029, -0.07, 0.16]])
        fitted = left_yoke(p, 0, resting=True)
        np.testing.assert_allclose(fitted[0] - p[0], [-0.029, 0.008, 0.0], atol=1e-7)
        np.testing.assert_array_equal(fitted[1:], p[1:])
        np.testing.assert_array_equal(fitted[:, 2], p[:, 2])

    def test_prints_are_checked_after_retake_selection(self):
        takes = {}
        for shot, n in (("11", 116), ("28a", 117)):
            rows = [
                dict(
                    shot=shot,
                    index=i,
                    collar={
                        who: dict(lower_neck=0, shirt_at_armhole=0, neck=45) for who in view.MEN
                    },
                )
                for i in range(1, n + 1)
            ]
            if shot == "11":
                rows[73].pop("collar")
                rows[72]["collar"]["Senior"]["lower_neck"] = 8
                self.assertEqual(view.summary(rows)["Senior"]["review"], [[73, 8, 0]])
                rows[72]["collar"]["Senior"]["lower_neck"] = 0
            takes[shot] = dict(collars=view.summary(rows))
            rows[0]["collar"].pop("Junior")
            with self.assertRaisesRegex(ValueError, "Missing collar"):
                view.summary(rows)
        self.assertIn("380", view.require(takes))
        takes["28a"]["collars"]["Junior"]["review"] = [[17, 0, 297]]
        with self.assertRaises(ValueError):
            view.require(takes)
        del takes["28a"]["collars"]
        with self.assertRaises(ValueError):
            view.require(takes)


@unittest.skipUnless(shutil.which(os.getenv("CXX", "g++")), "C++17 compiler required")
class Visibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        binary = Path(directory.name) / "garment_view.so"
        subprocess.run(
            [
                os.getenv("CXX", "g++"),
                "-std=c++17",
                "-fPIC",
                "-shared",
                str(HERE.parents[1] / "garment_view.cpp"),
                "-o",
                str(binary),
            ],
            check=True,
        )
        cls.kernel = view.bind_kernel(C.CDLL(str(binary)))

    def setUp(self):
        self.out = np.zeros((3, 4, 3), "f")
        self.p = np.array([[0, 0, 1.0, 0], [3, 0, 2.0, 1], [0, 3, 1.0, 0]], "f")
        self.f = np.array([[0, 1, 2]], np.int32)

    def test_perspective_correct_and_order_independent(self):
        view.draw(self.kernel, self.out, self.p, self.f, view.THROAT)
        # At (.5,.5) the second vertex has barycentric weight 1/6 but
        # is twice as close and contributes 2/7 of the surface attribute.
        np.testing.assert_allclose(self.out[0, 0], [7 / 6, view.THROAT, 2 / 7], atol=1.0e-6)
        self.assertEqual(self.out[2, 2, 0], 0.0)
        occluding = self.p.copy()
        occluding[:, 2] += 1.0
        view.draw(self.kernel, self.out, occluding, self.f[:, ::-1].copy(), view.COVER)
        view.draw(self.kernel, self.out, self.p, self.f, view.THROAT)
        self.assertEqual(self.out[0, 0, 1], view.COVER)

    def test_invalid_triangles_and_camera_planes(self):
        for bad in (-1, 3):
            with self.assertRaises(ValueError):
                view.draw(self.kernel, self.out, self.p, np.array([[1, 0, bad]], "i"), view.COVER)
        for bad in (np.inf, np.nan, -0.01, 0.0):
            self.p[2, 2] = bad
            with self.assertRaises(ValueError):
                view.draw(self.kernel, self.out, self.p, self.f, view.COVER)


if __name__ == "__main__":
    unittest.main()
