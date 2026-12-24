"""Regress the 28d CPU performance, contact proofs and editorial invariants."""

from copy import deepcopy
import json
import os
from pathlib import Path
import tempfile
import unittest

import numpy as np

import izakaya_audit as audit
from cut_motion import BOUNDS, FPS, TOTAL, digest
from izakaya_edit import COUNT, START, END, receipts, STILL_HEADER
from izakaya_lens import ALL, CUTS, mark, path, project
from izakaya_motion import take, wrist_angles, THUMB_SUPPORT
from izakaya_thumb_fit import calibrate
from izakaya_refine import verify as verify_hair, RECIPE
from toast_acting import ACCENT, acting
from toast_replay import OFFSETS, ORDER, matched
import wrist_inspector

D = Path(__file__).resolve().parent


def checked(name):
    return json.loads((D / (name + ".json")).read_bytes())


def viewer():
    body = (D / "kanpai-izakaya-rig.html").read_text(encoding="utf-8")
    return json.loads(body.split("const data=", 1)[1].split(";\n", 1)[0])


class WristTests(unittest.TestCase):
    def test_editorial_clock(self):
        self.assertEqual((START, END, COUNT, FPS), (4271, 4417, 146, 25))
        self.assertEqual((START, END), BOUNDS["28d"])
        ticks = [i for _, a, b, _ in CUTS for i in range(a, b + 1)]
        self.assertEqual(ticks, list(range(1, 147)))
        self.assertEqual([len(c[3]) for c in CUTS], [6, 2, 2, 2, 6])
        self.assertEqual(tuple(n for _, _, _, cast in CUTS[1:-1] for n in cast), ORDER)
        for i in ticks:
            # Even on the cut, the entire 126 degree shutter stays in this composition.
            for dt in (-0.175, 0.0, 0.175):
                self.assertEqual(mark(i), mark(i + dt))
                eye, aim, mm, stop = path(i + dt)
                self.assertTrue(mm > 0 and stop > 0 and np.linalg.norm(eye - aim) > 0.8)
                np.testing.assert_allclose(project(i + dt, aim), [0.5, 0.5], atol=1e-9)

    def test_six_performances(self):
        data = viewer()
        self.assertEqual(set(data), set(ALL))
        for name, actor in data.items():
            self.assertEqual(actor["accent"], ACCENT[name])
            self.assertEqual(actor["cuts"], [[i, j] for _, i, j, cast in CUTS if name in cast])
            old, new = actor["takes"]
            angles = np.array(new["m"])[:, -1]
            self.assertEqual(len(angles), COUNT)
            self.assertEqual(int(angles.argmax()) + 1, new["peak"])
            self.assertLess(angles.max(), 10, name)
            self.assertGreater(np.ptp(angles), 4, name)
            self.assertLess(abs(np.diff(angles)).max(), 0.54, name)
            self.assertLess(angles.max(), 0.45 * np.array(old["m"])[:, -1].max(), name)
            self.assertLess(abs(np.diff(angles, 2)).max(), 0.14, name)

    @unittest.skipUnless(os.environ.get("KANPAI_TAKE"), "Needs the source motion cache")
    def test_retarget_and_viewer(self):
        src = Path(os.environ["KANPAI_TAKE"])
        data = viewer()
        for name in ALL:
            t = take(src, name)
            old = acting(src, name)
            (tag,) = t.props
            original = wrist_angles(old, tag)[0]
            revised = wrist_angles(t, tag)[0]
            # Both curves advance in the original audio clock and still have a load response.
            self.assertLess(float(revised.max()), 0.45 * float(original.max()))
            np.testing.assert_array_equal(t.t, old.t)
            np.testing.assert_array_equal(t.world, old.world)
            for k in ("Arm", "Forearm", "Twist"):
                for s in (".R", ".L"):
                    self.assertAlmostEqual(t.L(k + s), old.L(k + s), delta=1e-10)
            for j, version in enumerate((old, t)):
                record = data[name]["takes"][j]
                rebuilt = wrist_inspector.axes(version)
                np.testing.assert_allclose(rebuilt["p"], record["p"], atol=1)
                np.testing.assert_allclose(rebuilt["m"], record["m"], atol=0.002)
            free = ".R" if tag == ".L" else ".L"
            for side in (tag, free):
                stats = audit.movement(t, side)
                self.assertLess(stats["peak_twist_step_deg"], 0.62, (name, side))
                self.assertLess(stats["peak_camera_fixed_second_difference_px"], 1.45, (name, side))

    def test_opposition_calibration(self):
        fitted = checked("izakaya-thumb")["actors"]
        self.assertEqual(set(fitted), set(ALL))
        for name, record in fitted.items():
            rows = record["points"]
            self.assertEqual(len(rows), 73)
            self.assertEqual(record["used"], sum(x["crossings"] == 0 for x in rows))
            self.assertLess(record["worst_error_mm"], 0.21, name)
            np.testing.assert_allclose(record["anchors"], THUMB_SUPPORT[name], rtol=0, atol=0.0001)
            if os.environ.get("KANPAI_TAKE"):
                fit = calibrate(Path(os.environ["KANPAI_TAKE"]), name, rows)
                np.testing.assert_allclose(fit["anchors"], record["anchors"], rtol=0, atol=0.0003)
                self.assertLess(fit["rms_mm"], 0.06, name)

    def test_fibre_exception_must_be_solved_and_traced(self):
        row = dict(frame=29, audit_pairs=3, after=1, peak_after_um=131.5, over_50um=1, over_100um=1)
        with self.assertRaises(ValueError):
            verify_hair(row, 10)
        row.update(after=0, peak_after_um=0, over_50um=0, over_100um=0, max_change_um=496.49)
        verify_hair(row, 10)
        row["refinement"] = dict(
            base_passes=10,
            base_pairs=2,
            base_peak_um=131.51,
            contact_rebuilds=1,
            root_peak_mm=0.00303,
            changed_points=760,
            points=476326,
            recipe_sha256=RECIPE,
            delta_p95_mm=0,
            delta_peak_mm=0.135764,
            attempts=[[1, 0, 0.0]],
        )
        verify_hair(row, 10)
        with self.assertRaises(ValueError):
            verify_hair(row, 12)
        for key, value in (
            ("contact_rebuilds", 2),
            ("root_peak_mm", 0.2),
            ("changed_points", 0),
            ("attempts", [[1, 1, 1.3]]),
        ):
            bad = deepcopy(row)
            bad["refinement"][key] = value
            with self.assertRaises(ValueError):
                verify_hair(bad, 10)
        row["max_change_um"] = 1081
        with self.assertRaises(ValueError):
            verify_hair(row, 10)

    def test_bad_envelopes_fail(self):
        separate = {}
        for j, n in enumerate(ALL):
            item = np.full((146, 3, 2, 3), float(j))
            item[:, :, 1, :] += 0.4
            separate[n] = item
        self.assertEqual(audit.spacing(separate, True)["checks"], 60 * COUNT)
        separate[ALL[1]][81, 2] = separate[ALL[0]][81, 0]
        with self.assertRaises(ValueError):
            audit.spacing(separate, True)

    def test_changed_pixels_fail(self):
        with tempfile.TemporaryDirectory() as root:
            q = Path(root)
            s = dict(
                engine="CYCLES",
                device="CPU",
                shot="28d",
                width=1280,
                height=720,
                fps=25,
                motion=dict.fromkeys(ALL),
                passes=10,
                samples=40,
            )
            (q / "production.json").write_text(json.dumps(dict(settings=s)))
            image = q / "0001.png"
            image.write_bytes(STILL_HEADER)
            image.with_suffix(".json").write_text(
                json.dumps(dict(frame=1, view=mark(1)[0], settings=s, sha256="0" * 64))
            )
            with self.assertRaisesRegex(ValueError, "Changed or duplicate"):
                receipts(q)


class DeliveryTests(unittest.TestCase):
    def test_grip_and_contact(self):
        data = checked("izakaya-geometry")
        self.assertEqual(data["actor_frames"], 876)
        self.assertEqual(data["section_count"], 12264)
        self.assertEqual(data["lining_tests"], 37 * COUNT)
        self.assertEqual(data["cups"]["checks"] + data["cups_vs_arms"]["checks"], 10950)
        self.assertGreater(data["cups_vs_arms"]["closest"]["lower_bound_mm"], 0)
        self.assertEqual(set(data["actors"]), set(ALL))
        for n, a in data["actors"].items():
            audit.validate(a, a["face"])
            self.assertEqual(len(a["surface"]["groups"]), 6)
            gap_min, gap_max = a["surface"]["distal_thumb_to_index_mm"]
            self.assertGreater(gap_min, 0, n)
            self.assertLessEqual(gap_min, gap_max, n)
            self.assertLess(gap_max, 1.0, n)
            for key in ("grip", "free"):
                section = a["sections"][key]
                self.assertEqual(section["samples"], COUNT)
                for dim in ("peak_depth_change_mm", "peak_width_change_mm"):
                    self.assertLess(section[dim], 0.06 if key == "grip" else 0.15, n)
            self.assertLess(a["hands"]["grip"]["peak_twist_deg"], 10)
            self.assertLess(a["hands"]["grip"]["peak_bend_deg"], 10)
            self.assertLess(a["revised"]["peak_shoulder_rise_mm"], 30)
            self.assertLess(a["revised"]["peak_wrist_in_handle_space_mm"], 0.001)
            self.assertLess(
                a["revised"]["peak_rim_acceleration_m_s2"],
                a["original"]["peak_rim_acceleration_m_s2"],
            )
            invalid = deepcopy(a)
            invalid["surface"]["sheet_intersections"] = {"sleeve": 1}
            with self.assertRaises(ValueError):
                audit.validate(invalid, a["face"])

    def test_photography(self):
        report = checked("izakaya-geometry")
        p = report["production"]
        spec = p["settings"]
        self.assertEqual(
            (spec["device"], spec["engine"], spec["width"], spec["height"]),
            ("CPU", "CYCLES", 1280, 720),
        )
        self.assertEqual((spec["fps"], spec["passes"], spec["shutter"]), (25, 10, 126))
        self.assertEqual(len(set(f["sha256"] for f in p["frames"])), COUNT)
        self.assertEqual(set(spec["motion"]), set(ALL))
        self.assertEqual(len(p["grooms"]), 6)
        self.assertGreater(p["strands"], 50000)
        for i, row in enumerate(p["frames"], 1):
            self.assertEqual((row["frame"], row["view"]), (i, mark(i)[0]))
        for g in p["grooms"].values():
            self.assertEqual(g["sampled_frames"], COUNT)
            self.assertGreater(g["pairs"], 0)
            self.assertEqual(g["above_50um"], 0)
            self.assertEqual(g["frames_with_residual"], 0)
            for repair in g["refinements"].values():
                self.assertEqual(repair["recipe_sha256"], RECIPE)
                self.assertEqual(repair["attempts"][-1][1:], [0, 0])
        for shot in report["cameras"].values():
            self.assertGreater(np.min(shot["wrist_grip_eyes"]), 0)
            self.assertLess(np.max(shot["wrist_grip_eyes"]), 1)
        for name in ALL:
            damaged = dict(spec, version="after", actor=name, motion="unknown")
            with self.assertRaises(ValueError):
                matched(damaged, spec, name)

    def read_movie(self, part):
        name = "kanpai-izakaya-" + part
        row = checked(name)
        movie = D / (name + ".mp4")
        if movie.stat().st_size < 256 and movie.read_bytes().startswith(b"version https://git-lfs"):
            self.assertIn("oid sha256:" + row["sha256"], movie.read_text())
        else:
            self.assertEqual(row["sha256"], digest(movie))
        return row

    def test_cut(self):
        clean, title, film = [self.read_movie(p) for p in ("720p", "lyrics", "mv")]
        base = checked("kanpai-performance-mv")
        self.assertEqual(clean["source_frames"], [START, END])
        self.assertEqual(clean["soundtrack"], title["soundtrack"])
        self.assertEqual(title["lyrics"], ["ja", "zh-Hant"])
        self.assertEqual(title["pixel_checks"]["captioned_frames"], 145)
        self.assertEqual(title["pixel_checks"]["all_frames"], 146)
        self.assertEqual(
            (film["frames"], film["chapters"], film["unmodified_frames"]),
            (TOTAL, 36, TOTAL - COUNT),
        )
        self.assertEqual(film["insert_sha256"], title["sha256"])
        self.assertEqual(film["source_sha256"], base["sha256"])
        for k in (
            "soundtrack",
            "chapters",
            "languages",
            "fps",
            "cues",
            "lyrics_sha256",
            "subtitle_streams",
        ):
            self.assertEqual(film[k], base[k])

    def test_hands(self):
        detail = self.read_movie("hands")
        self.assertEqual(detail["frames"], len(OFFSETS) * len(ALL))
        self.assertEqual(list(detail["sequence"]), list(ORDER))
        stage = checked("izakaya-geometry")["production"]
        photos = set()
        for i, n in enumerate(ORDER):
            row = detail["sequence"][n]
            self.assertEqual(row["source_first"], ACCENT[n] + OFFSETS.start)
            self.assertEqual(row["source_last"], ACCENT[n] + OFFSETS.stop - 1)
            self.assertEqual(row["cut_first"], i * len(OFFSETS) + 1)
            self.assertEqual(row["cut_last"], (i + 1) * len(OFFSETS))
            self.assertLess(row["peak_angle_deg"], 10)
            frames = stage["frames"][row["source_first"] - 1 : row["source_last"]]
            self.assertEqual(row["stage_frames"], [r["sha256"] for r in frames])
            self.assertEqual(len(row["side_frames"]), len(OFFSETS))
            photos.update(row["side_frames"])
            self.assertEqual(row["peak_after_um"], 0)
            self.assertEqual(
                row["refinements"],
                {
                    k: v
                    for k, v in stage["grooms"][n]["refinements"].items()
                    if row["source_first"] <= int(k) <= row["source_last"]
                },
            )
        self.assertEqual(len(photos), detail["frames"])

    def test_before_and_after(self):
        from toast_compare import curves, poses

        comp = self.read_movie("compare")
        detail = self.read_movie("hands")
        self.assertEqual(comp["source"], detail["sha256"])
        self.assertEqual(comp["soundtrack"], detail["soundtrack"])
        self.assertEqual(comp["frames"], detail["frames"])
        self.assertEqual(comp["fps"], FPS)
        self.assertEqual(comp["samples"]["after"], detail["samples"])
        self.assertGreater(comp["samples"]["before"], 0)
        self.assertEqual(tuple(comp["actors"]), ORDER)
        self.assertEqual(comp["offsets"], [OFFSETS.start, OFFSETS.stop - 1])
        self.assertEqual(comp["dimensions"], [1280, 720])
        previous_images = {h for frames in comp["before_frames"].values() for h in frames}
        self.assertEqual(len(previous_images), comp["frames"])
        rig = poses()
        for actor in ORDER:
            old, new = curves(rig, actor)
            self.assertEqual(len(old), len(OFFSETS))
            self.assertEqual(len(new), len(old))
            row = detail["sequence"][actor]
            self.assertEqual(len(comp["before_frames"][actor]), len(OFFSETS))
            self.assertTrue(previous_images.isdisjoint(row["side_frames"]))
            self.assertAlmostEqual(new[-OFFSETS.start], row["accent_angle_deg"], delta=0.0007)
            self.assertAlmostEqual(max(new), row["peak_angle_deg"], delta=0.0007)
            self.assertGreater(max(old), 20)
            self.assertLess(max(new), 10)

    def test_offline_photos(self):
        import base64
        import io
        from zipfile import ZipFile
        from PIL import Image

        package = D / "kanpai-izakaya-review.zip"
        if package.stat().st_size < 256:
            pointer = package.read_text()
            self.assertRegex(
                pointer, r"^version https://git-lfs.github.com/spec/v1\noid sha256:[0-9a-f]{64}"
            )
            return
        with ZipFile(package) as archive:
            self.assertEqual(archive.namelist(), ["kanpai-izakaya-both.html"])
            page = archive.read(archive.namelist()[0]).decode("utf-8")
        self.assertEqual(json.loads(page.split("const data=", 1)[1].split(";\n", 1)[0]), viewer())
        film = json.loads(page.split("const source=", 1)[1].split(";\n", 1)[0])
        self.assertTrue(film["series"])
        self.assertEqual(film["start"], OFFSETS.start)
        self.assertEqual(len(film["stage"]), COUNT)
        self.assertEqual(set(film["players"]), set(ALL))
        images = list(film["stage"])
        for n in ALL:
            p = film["players"][n]
            images.append(p["top"])
            for key in ("old", "side"):
                self.assertEqual(len(p[key]), len(OFFSETS))
                images.extend(p[key])
        self.assertEqual(len(set(images)), COUNT + len(ALL) * (1 + 2 * len(OFFSETS)))
        for image in images:
            with Image.open(io.BytesIO(base64.b64decode(image, validate=True))) as photo:
                self.assertEqual((photo.format, photo.size), ("WEBP", (832, 468)))


if __name__ == "__main__":
    unittest.main()
