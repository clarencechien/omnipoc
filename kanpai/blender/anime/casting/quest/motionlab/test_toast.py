"""Regression tests for the released CPU heads, 28d rig and two cuts."""

import csv
import json
import os
from pathlib import Path
import unittest

import numpy as np
from PIL import Image
from toast_cut import COUNT, ORDER, digest
from toast_acting import ACCENT, frames, acting
from toast_audit import check_pair, sample, summary
from toast_view import pack

D = Path(__file__).resolve().parent


def read(name):
    return json.loads((D / (name + ".json")).read_bytes())


class ToastTests(unittest.TestCase):
    def test_full_arms(self):
        report = read("toast-audit")
        self.assertEqual(set(report["actors"]), set(ORDER))
        self.assertTrue(report["surfaces"])
        self.assertEqual(report["paired_frames"], 6 * 146)
        for n, t in report["actors"].items():
            after = t["adjusted"]["held"]
            self.assertLess(after["peak_shoulder_rise_mm"], 35, n)
            self.assertLess(after["peak_wrist_bend_deg"], 23, n)
            self.assertGreater(after["minimum_elbow_flex_deg"], 38, n)
            self.assertLess(after["peak_wrist_in_handle_space_mm"], 0.001, n)
            for key in (
                "peak_rim_acceleration_m_s2",
                "peak_shoulder_advance_mm",
                "peak_wrist_bend_deg",
            ):
                self.assertLess(after[key], t["source"]["held"][key], n)
            for version in ("source", "adjusted"):
                s = t[version]["surface"]
                self.assertEqual(set(s["arms"]), {".R", ".L"})
                self.assertEqual(s["frames"], 146)
                self.assertFalse(s["intersections"], n)
                self.assertLess(t[version]["join_error_mm"], 0.001, n)
            self.assertGreater(t["adjusted"]["surface"]["free_arm_box_clearance_mm"], 0)
            lo, hi = t["adjusted"]["surface"]["radial_gap_mm"]
            self.assertTrue(0 < lo <= hi < 2)

    def test_ensemble_spacing(self):
        data = read("toast-spacing")
        self.assertEqual(set(data["actors"]), set(ORDER))
        self.assertEqual((data["shot"], data["frames"], data["fps"]), ("28d", 146, 25))
        cups = {(a, b, "cup") for a in ORDER for b in ORDER if a < b}
        arms = {
            (a, b, "arm" + side) for a in ORDER for b in ORDER if a != b for side in (".L", ".R")
        }
        for group, expected in (("cup_pairs", cups), ("cup_to_other_arm", arms)):
            table = data[group]
            self.assertEqual(table["pairs"], len(expected))
            self.assertEqual(table["checks"], 146 * len(expected))
            self.assertEqual(len(table["minima"]), len(expected))
            actual = set()
            for row in table["minima"]:
                a, b = row["cup"], row["other"]
                if group == "cup_pairs":
                    a, b = sorted((a, b))
                actual.add((a, b, row["target"]))
                self.assertGreater(row["lower_bound_mm"], 0)
                self.assertIn(row["frame"], range(1, 147))
            self.assertEqual(actual, expected)
            self.assertEqual(
                min(table["minima"], key=lambda x: x["lower_bound_mm"]), table["closest"]
            )

    def test_seams(self):
        data = read("toast-sleeves")
        self.assertEqual(set(data), set(ORDER))
        for n, t in data.items():
            self.assertEqual(t["frames"], 146)
            if n in ("Bob", "Pony"):
                self.assertIsNone(
                    t["dart_error_mm"]
                )  # Blouse and cardigan have no separate topstitch.
            else:
                self.assertLess(t["dart_error_mm"], 0.001)
            sleeves = [row for k, row in t.items() if k.endswith((".R", ".L"))]
            self.assertEqual(len(sleeves), 2, n)
            for s in sleeves:
                self.assertLess(s["seam_shift_mm"], 0.001, n)
                for k in ("cap_dense_turn_p95_deg", "cap_turn_p95_deg"):
                    self.assertLess(s["fitted"][k], s["raw"][k], n)

    def test_lids_mouth_and_glasses(self):
        data = read("toast-geometry")
        self.assertEqual(set(data), set(ORDER))
        for n, v in data.items():
            self.assertEqual(v["eyes_tested"], 292)
            self.assertTrue(all(v["eyes_closed_by_side"].values()))
            self.assertTrue(all(v["eyes_open_by_side"].values()))
            self.assertLess(v["max_seam_mm"], 0.001)
            self.assertGreater(v["min_open_pupil_clearance_mm"], 0)
            self.assertLess(v["relaxed_lip_gap_mm"], 0.4, n)
            self.assertFalse(v["lid_or_lip_issues"] or v["glasses"], n)
            self.assertEqual(v["glasses_tests"], 730 if n in ("Lead", "Senior") else 0)

    def test_offline_viewer_matches_kinematics(self):
        html = (D / "kanpai-toast-rig.html").read_text()
        payload = json.loads(html.split("const data=", 1)[1].split(";\n", 1)[0])
        with (D / "toast-audit.csv").open() as src:
            rows = list(csv.DictReader(src))
        self.assertEqual(len(rows), 1752)
        for n in ORDER:
            self.assertEqual(payload[n]["accent"], ACCENT[n])
            self.assertEqual(payload[n]["first"], frames(n)[0])
            for i, key in enumerate(("source", "adjusted")):
                series = payload[n]["takes"][i]
                data = [row for row in rows if row["actor"] == n and row["version"] == key]
                self.assertEqual([int(v["frame"]) for v in data], list(range(1, 147)))
                self.assertEqual(np.shape(series["p"]), (146, 40, 3))
                values = [
                    [
                        float(row[x])
                        for x in ("shoulder_rise_mm", "elbow_flex_deg", "wrist_bend_deg")
                    ]
                    for row in data
                ]
                np.testing.assert_allclose(series["m"], values, atol=0.05001)

    @unittest.skipUnless(os.environ.get("KANPAI_TAKE"), "Set KANPAI_TAKE to rebuild 28d")
    def test_live_retarget(self):
        work = Path(os.environ["KANPAI_TAKE"])
        data = read("toast-audit")["actors"]
        viewer = (D / "kanpai-toast-rig.html").read_text()
        scene = json.loads(viewer.split("const data=", 1)[1].split(";\n", 1)[0])
        for n in ORDER:
            original = acting(work, n, improved=False)
            revised = acting(work, n)
            check_pair(original, revised)
            side = data[n]["side"]
            for i, (v, t) in enumerate((("source", original), ("adjusted", revised))):
                measured = summary(sample(t, side))
                for key, value in data[n][v]["held"].items():
                    self.assertAlmostEqual(value, measured[key], delta=0.002, msg=(n, v, key))
                np.testing.assert_allclose(pack(t)["p"], scene[n]["takes"][i]["p"], atol=1)
                for k, q in t.controls.items():
                    self.assertEqual(q.shape, (146,))
                    self.assertTrue(np.all(np.isfinite(q)), (n, k))
                self.assertLessEqual(np.max(np.abs(np.diff(t.at("Wrist" + side), axis=0))), 0.05, n)
                self.assertLessEqual(
                    np.max(np.abs(np.diff(t.at("Forearm" + side), axis=0))), 0.05, n
                )
                self.assertGreater(t.controls["jaw"][ACCENT[n] - 1], 0.2, n)
                self.assertLess(t.controls["jaw"][frames(n)[0] - 1], 0.05, n)
                self.assertTrue(np.all(t.controls["press"][t.controls["jaw"] == 0] == 1))

    def test_contact_sheets_and_location(self):
        for label, pixels in {
            "character-compare": (1680, 3220),
            "character-cast": (2400, 3233),
            "character-expressions": (2413, 3217),
            "toast-ensemble": (1280, 720),
            "toast-bob-junior": (960, 540),
            "toast-pony-host": (960, 540),
            "toast-lead-senior": (960, 540),
            "toast-location": (1928, 1088),
            "toast-compare": (1560, 3636),
            "toast-front": (1456, 972),
        }.items():
            with Image.open(D / f"kanpai-{label}.jpg") as photo:
                self.assertEqual(photo.format, "JPEG", label)
                self.assertEqual(photo.size, pixels, label)
                photo.load()

    def test_conform(self):
        t = read("kanpai-toast")
        self.assertEqual(
            (t["device"], t["fps"], t["frames"], t["native_px"]), ("CPU", 25, 228, [480, 480])
        )
        self.assertEqual(list(t["source_frames"]), list(ORDER))
        self.assertEqual(t["music_seconds"], [10.80, 19.92])
        self.assertEqual(COUNT, 228)
        self.assertEqual(len(set(t["jpeg_sha256"].values())), COUNT)
        for n in ORDER:
            self.assertEqual(t["source_frames"][n], [frames(n)[0], frames(n)[-1]])
            self.assertIn(ACCENT[n], frames(n))
            for i in frames(n):
                self.assertIn(f"{n}-after-{i:03}.jpg", t["jpeg_sha256"])
        for filename, sha in t["files"].items():
            path = D / filename
            if path.stat().st_size < 256 and path.read_bytes().startswith(
                b"version https://git-lfs"
            ):
                self.assertIn("oid sha256:" + sha, path.read_text())
            else:
                self.assertEqual(digest(path), sha)


if __name__ == "__main__":
    unittest.main()
