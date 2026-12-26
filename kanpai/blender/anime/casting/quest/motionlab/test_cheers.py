"""Regression checks for the six-actor tavern retake, camera and recut."""

from copy import deepcopy
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np

from cheers_audit import hand, last, response, take
from cheers_cloth import compress
from cheers_fibre import EXTENSION, ROOT_WEIGHT, validate_projection
from cheers_macro import OnHandle, basis, digits, moments
from cheers_compare import SHOTS, SIZE
import cheers_design as design
import cheers_edit as edit
from cheers_portrait import LENGTH, ORDER, frames, offsets, track, project
from grip_audit import check_forces
from izakaya_audit import validate
from izakaya_lens import ALL, features, mark
from joints import point, unit
from toast_acting import ACCENT

M = Path(__file__).resolve().parent
WORK = os.getenv("KANPAI_TAKE")
CACHE = os.getenv("KANPAI_CHEERS_CACHE")


class Editorial(unittest.TestCase):
    def test_two_palm_patches_cannot_move_the_finger_peak(self):
        load = np.ones((146, 7))
        load[90, :2] = 450.0
        load[40, 6] = 2.0
        self.assertEqual(moments(load), (1, 41))
        self.assertEqual(digits(load)[90], 5.0)
        for bad in (load[:110], np.zeros_like(load), -load, load * np.nan):
            with self.assertRaises(ValueError):
                moments(bad)

    def test_stalled_fibre_projection_requires_an_identified_rebuild(self):
        record = dict(
            attempts=[[l, 1, 1.195] for l in range(1, 4)] + [[4, 0, 0.0]],
            root_peak_mm=0.030226,
            delta_peak_mm=0.00136,
        )
        with self.assertRaises(ValueError):
            validate_projection(record)
        record["root_projection"] = dict(
            source_sha256=EXTENSION, attempt=4, minimum_weight=ROOT_WEIGHT
        )
        validate_projection(record)
        for mod in [dict(root_peak_mm=0.191), dict(delta_peak_mm=2.3), dict(root_projection={})]:
            with self.assertRaises(ValueError):
                validate_projection({**record, **mod})
        record["attempts"][-1] = [4, 1, 1.195]
        with self.assertRaises(ValueError):
            validate_projection(record)

    def test_each_design_panel_is_paired_once(self):
        self.assertEqual(set(design.TILES), set(ORDER))
        self.assertEqual(
            {(x, y) for _, x, y in design.TILES.values()},
            {(i, j) for i in range(3) for j in range(2)},
        )
        self.assertEqual(edit.digest(design.DESIGN), design.DESIGN_SHA)
        with self.assertRaises(ValueError):
            design.crop([dict(eye=[0.5, 0.1], crown=[0.5, 0.02], mouth=[0.5, 0.90])] * LENGTH)

    def test_every_insert_is_on_the_original_clock(self):
        selection = edit.choices()
        self.assertEqual(list(selection), list(range(1, 147)))
        self.assertEqual(set(ORDER), set(ALL))
        self.assertEqual([i for i, n in selection.items() if n], list(range(16, 107)))
        self.assertEqual(mark(107)[1], 107)
        for name in ORDER:
            ticks = list(frames(name))
            self.assertEqual(len(ticks), LENGTH)
            self.assertEqual([i + ACCENT[name] for i in offsets(name)], ticks)
            self.assertIn(ACCENT[name], ticks)
            actual = [k for k, v in selection.items() if v == name]
            self.assertEqual(list(range(actual[0], actual[-1] + 1)), actual)
            self.assertTrue(set(actual).issubset(ticks))

    def test_ambiguous_or_missing_cuts_fail(self):
        for change in ((0, ("Junior", 16, 31)), (0, ("Junior", 12, 30)), (2, ("Pony", 45, 59))):
            i, replacement = change
            sequence = list(edit.INSERTS)
            sequence[i] = replacement
            with patch.object(edit, "INSERTS", sequence), self.assertRaises(ValueError):
                edit.choices()

    def test_matched_pairs_cover_both_sides_of_each_two_shot(self):
        self.assertEqual({r[0] for r in SHOTS}, set(ALL))
        for name, _, a, b, x, y in SHOTS:
            self.assertEqual(mark(a), mark(b))
            _, first, last_tick, actors = mark(a)
            self.assertIn(name, actors)
            self.assertEqual((a, b), (first, last_tick))
            self.assertTrue(0 <= x <= 1280 - SIZE and 0 <= y <= 720 - SIZE)
            self.assertEqual((x % 2, y % 2), (0, 0))


class Cloth(unittest.TestCase):
    def test_inside_relief_has_anchors_and_is_pose_specific(self):
        v = np.linspace(0, 1, 35)
        w = np.arange(16) * np.pi / 8
        q = np.empty((5, len(v), len(w), 3))
        q[..., 0] = np.cos(w)
        q[..., 1] = np.sin(w) + 2 * (v**2)[:, None]
        q[..., 2] = v[:, None]
        offset = compress(q, np.array([0.0, 92.0, 102.0, 115.0, 141.0]))
        np.testing.assert_array_equal(offset[:2], 0)
        np.testing.assert_array_equal(offset[:, [0, -1]], 0)
        np.testing.assert_array_equal(offset[:, :, 0], 0)
        np.testing.assert_array_equal(offset[-1], offset[-2])
        mag = np.linalg.norm(offset.reshape(5, -1), axis=1)
        self.assertTrue(mag[1] < mag[2] < mag[3])
        np.testing.assert_allclose(
            offset, compress(q + [10, 12, -3], np.array([0, 92, 102, 115, 141])), atol=1e-13
        )


@unittest.skipUnless(WORK, "Needs original motion npz")
class Performance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cast = {n: take(Path(WORK), n) for n in ALL}

    def test_grip_and_joint_continuity(self):
        turns = []
        for name, t in self.cast.items():
            earlier = last(Path(WORK), name)
            measurements, curves = response(t, earlier)
            self.assertLess(measurements["peak_joint_gap_mm"], 0.001)
            self.assertLess(measurements["current"]["peak_bend_deg"], 6.5)
            self.assertGreater(measurements["wrist_path_delta_mm"], 5)
            self.assertEqual(np.shape(curves["flexion_deg"]), (146, 5, 2))
            self.assertEqual(np.shape(curves["digit_tips_mm"]), (146, 5, 3))
            self.assertTrue(all(measurements["blink_frames"]))
            keys = np.flatnonzero(earlier.controls["jaw"] < 0.005)
            self.assertTrue((t.controls["jaw"][keys] <= 0.005).all())
            turns.append(t.exchange)
        self.assertEqual(np.linalg.matrix_rank(turns), 6)

    def test_six_performances_keep_their_individual_laughs(self):
        def laugh(name, key):
            f = ACCENT[name] - 1
            return self.cast[name].controls[key][f - 4 : f + 14]

        # The short-haired guest waits to laugh. Validate the timing in
        # local coordinates so mere time offsets cannot pass the test.
        bob = laugh("Bob", "blink")
        pony = laugh("Pony", "blink")
        self.assertLess(bob[8], 0.25)
        self.assertGreater(pony[8], 0.95)
        self.assertTrue(1 <= np.sum(bob > 0.95) <= 4)
        self.assertGreaterEqual(np.sum(pony > 0.95), 8)
        self.assertLess(laugh("Bob", "jaw")[4], 0.72 * laugh("Pony", "jaw")[4])
        for k in ("smile", "jaw"):
            v = np.stack([laugh(name, k) for name in ORDER])
            self.assertEqual(np.linalg.matrix_rank(v), len(ORDER))

    def test_cuts_show_the_eyes_and_allow_recovery_from_the_laugh(self):
        for name, start, last_tick in edit.INSERTS:
            eyes = np.stack([self.cast[name].controls["close_" + side] for side in ("l", "r")])
            window = frames(name)
            # The full performance can include a long, eyes-shut laugh;
            # we need to see the recovery as well as its anticipation.
            for i in (window[0], window[-1], start):
                self.assertLess(eyes[:, i - 1].max(), 0.2, (name, i))
            on_song = eyes[:, start - 1 : last_tick]
            self.assertGreater(np.mean(on_song.max(axis=0) < 0.3), 2 / 3, name)

    def test_shifted_mug_is_rejected(self):
        t = deepcopy(self.cast["Bob"])
        (tag,) = t.props
        t.props[tag][61, 0, 3] += 0.001
        with self.assertRaisesRegex(ValueError, "Wrist slid"):
            hand(t, tag)

    def test_principal_marks_and_focus(self):
        for name, t in self.cast.items():
            marks = features(t)
            lens = track(t)
            for i in frames(name):
                pose = lens(i)
                view, at, focal, stop, sharp = pose
                axis = unit(at - view)
                focus = 1000 * (sharp - view) @ axis
                for k in ("eye", "mouth", "wrist", "top", "base", "handle"):
                    p = marks[k][i - 1]
                    u = project(pose, p)
                    self.assertTrue(np.all((0 < u) & (u < 1)), (name, i, k, u))
                    if k in ("eye", "handle"):
                        z = 1000 * (p - view) @ axis
                        blur = 1280 / 36 * focal**2 * abs(focus - z) / (stop * z * (focus - focal))
                        self.assertLess(blur, 1.1 if k == "eye" else 2.2, (name, i, k, blur))
                np.testing.assert_allclose(project(pose, at), [0.5, 0.5], atol=1e-11)

    def test_gripping_digits_clear_both_lyric_lines(self):
        # Measure the actual moving fingertips and knuckles in frame.
        # The first line starts near y=.84. Reserve space for the pads.
        for name, first, last_tick in edit.INSERTS:
            t = self.cast[name]
            (tag,) = t.props
            base = features(t)["base"]
            fingers = [
                point(t.world, t.at(f"Finger.{j}.{k}" + tag, 1))
                for j in range(1, 6)
                for k in range(1, 4)
            ]
            lens = track(t)
            for i in range(first, last_tick + 1):
                pose = lens(i)
                uv = np.array([project(pose, p[i - 1]) for p in fingers])
                self.assertLess(uv[:, 1].max(), 0.812, (name, i))
                self.assertLess(project(pose, base[i - 1])[1], 0.824, (name, i))
                self.assertTrue((0.05 < uv).all() and (uv < 0.95).all())

    def test_single_window_covers_the_motion_of_each_head(self):
        for name, t in self.cast.items():
            m = features(t)
            lens = track(t)
            marks = [{k: project(lens(i), p[i - 1]) for k, p in m.items()} for i in frames(name)]
            x, y, w, h = design.crop(marks)
            self.assertTrue(x % 2 == 0 and y % 2 == 0)
            self.assertTrue(x >= 0 and y >= 0 and x + w <= 1280 and y + h <= 720)

    def test_opposing_angles_keep_the_arm_and_handle_legible(self):
        for name, t in self.cast.items():
            m = features(t)
            for reverse in (False, True):
                lens = track(t, reverse)
                ticks = [ACCENT[name] - 4] if reverse else frames(name)
                for i in ticks:
                    pose = lens(i)
                    marks = {k: project(pose, p[i - 1]) * [1280, 720] for k, p in m.items()}
                    # Flag an arm that points directly into the lens
                    # or fingers hidden behind the body of the glass.
                    for a, b in (("elbow", "wrist"), ("cup", "handle")):
                        span = np.linalg.norm(marks[a] - marks[b])
                        self.assertGreater(span, 62, (name, i, a, b, span))
                    for k in ("eye", "wrist", "handle", "top", "base"):
                        q = marks[k]
                        self.assertTrue(np.all((0 < q) & (q < [1280, 720])), (name, i, k, q))

    def test_post_camera_locks_the_wrist_and_mug_but_not_the_fingers(self):
        for name, t in self.cast.items():
            (tag,) = t.props
            path = OnHandle.track(t)
            marks = features(t)
            fixed = ("base", "top", "cup", "handle", "wrist")
            reference = [project(path(1), marks[k][0]) for k in fixed]
            tips = [point(t.world, t.at(f"Finger.{n}.3" + tag, 1)) for n in range(1, 6)]
            moving = []
            for i in range(146):
                pose = path(i + 1)
                view, at, _, _, _, up = pose
                self.assertAlmostEqual(np.linalg.det(basis(view, at, up)), 1.0)
                flat = [project(pose, marks[k][i]) for k in fixed]
                np.testing.assert_allclose(flat, reference, atol=1e-6)
                moving.append([project(pose, p[i]) for p in tips])
            uv = np.asarray(moving)
            self.assertTrue(((uv > 0.12) & (uv < 0.88)).all(), name)
            self.assertGreater(np.ptp(uv * [1280, 720], axis=0).max(), 2, name)

    @unittest.skipUnless(CACHE, "Needs Blender bake and all three shutter checks")
    def test_real_pad_response_and_surfaces(self):
        root = Path(CACHE)
        for name, t in self.cast.items():
            with np.load(root / (name + "-load.npz")) as source:
                loads = check_forces(dict(source), t)
            self.assertGreater(min(loads["area_force_correlation"]), 0.75)
            face = json.loads((root / (name + "-face.json")).read_bytes())
            for suffix, off in (("", 0), ("-open", -0.175), ("-close", 0.175)):
                row = json.loads((root / "validation" / (name + suffix + ".json")).read_bytes())
                self.assertEqual(row["actor"], name)
                self.assertEqual(row["offset"], off)
                validate(row, face)
                row["surface"]["sheet_intersections"] = 1
                with self.assertRaises(ValueError):
                    validate(row, face)


def read(name):
    return json.loads((M / name).read_bytes())


def release(part):
    return read("kanpai-cheers-" + part + ".json")


@unittest.skipUnless((M / "cheers-geometry.json").is_file(), "Needs the published group take")
class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read("cheers-geometry.json")
        cls.tracks = read("cheers-tracks.json")["actors"]
        cls.film = cls.report["photography"]

    def test_actor_motion_and_shutter(self):
        self.assertEqual(self.report["exposure_samples"], 146 * 6 * 3)
        self.assertEqual(set(self.tracks), set(ALL))
        for name, row in self.tracks.items():
            actor = self.report["actors"][name]
            validate(actor, actor["face"])
            for phase, k in (("open", -0.175), ("close", 0.175)):
                rec = self.report["shutter_samples"][phase]
                self.assertEqual(rec["offset"], k)
                surface = rec["surfaces"][name]
                self.assertGreater(surface["minimum_radial_clearance_mm"], 0)
            for k in ("peak_bend_deg", "peak_twist_deg", "peak_bend_step_deg"):
                self.assertLess(actor["hands"]["grip"][k], actor["previous_grip"][k])
            before = np.array(row["previous"])
            after = np.array(row["current"])
            self.assertTrue((np.abs(after[:, :2]).max(0) < np.abs(before[:, :2]).max(0)).all())
            self.assertLess(after[:, 2].max(), before[:, 2].max())
            self.assertEqual(np.shape(row["digit_tips_mm"]), (146, 5, 3))
            self.assertEqual(np.shape(row["flexion_deg"]), (146, 5, 2))
            self.assertEqual(len(row["expressions"]["values"]), 146)
            self.assertTrue((np.ptp(row["expressions"]["values"], axis=0) > 0.1).all())
            self.assertEqual(self.film["settings"]["pads"][name], actor["load"]["sha256"])
            self.assertEqual(self.film["grooms"][name]["above_50um"], 0)
            self.assertEqual(self.film["grooms"][name]["sampled_frames"], 146)

    def test_root_rebuilds_are_local_and_the_last_audit_is_clear(self):
        info = self.film["root_projection"]
        self.assertEqual(info["source_sha256"], EXTENSION)
        self.assertIn(45, info["frames"]["Senior"])
        for name, groom in self.film["grooms"].items():
            self.assertEqual(groom["frames_with_residual"], 0)
            for tick, entry in groom["refinements"].items():
                validate_projection(entry)
                self.assertEqual(
                    int(tick) in info["frames"].get(name, []), "root_projection" in entry
                )

    def test_ensemble_and_lyrics(self):
        settings = self.film["settings"]
        self.assertEqual(
            [settings[k] for k in ("device", "engine", "width", "height", "samples", "shutter")],
            ["CPU", "CYCLES", 1280, 720, 48, 126],
        )
        for name, sha in settings["scripts"].items():
            if name.startswith("cheers_"):
                self.assertEqual(edit.digest(M / name), sha)
        self.assertEqual([r["frame"] for r in self.film["frames"]], list(range(1, 147)))
        self.assertEqual(len({r["sha256"] for r in self.film["frames"]}), 146)
        clean = release("720p")
        title = release("lyrics")
        self.assertEqual(clean["soundtrack"], title["soundtrack"])
        self.assertEqual(title["pixel_checks"]["captioned_frames"], 145)
        self.assertEqual(title["lyrics"], ["ja", "zh-Hant"])
        for key in ("mv", "mv-hq"):
            base = read("kanpai-grip-" + key + ".json")
            film = release(key)
            self.assertEqual(film["soundtrack"], base["soundtrack"])
            self.assertEqual(film["source_sha256"], base["sha256"])
            self.assertEqual(film["insert_sha256"], title["sha256"])
            self.assertEqual(film["unmodified_frames"], 4794)
        if (M / "kanpai-cheers-compare.json").exists():
            pair = release("compare")
            self.assertEqual(pair["left"], read("kanpai-grip-720p.json")["sha256"])
            self.assertEqual(pair["right"], clean["sha256"])
            self.assertEqual(pair["frames"], 134)

    @unittest.skipUnless(
        (M / "kanpai-cheers-portraits.json").exists(), "Needs the portrait edition"
    )
    def test_portraits_and_inserts(self):
        solo = release("portraits")
        half = release("portraits-half")
        self.assertEqual(solo["camera_sha256"], edit.digest(M / "cheers_portrait.py"))
        self.assertEqual(half["source_sha256"], solo["sha256"])
        self.assertEqual((half["frames"], half["fps"]), (270, 12.5))
        pictures = set()
        for name in ORDER:
            meta = solo["sequence"][name]
            self.assertEqual(
                meta["stage"], [self.film["frames"][i - 1]["sha256"] for i in frames(name)]
            )
            self.assertEqual(meta["source_first"], frames(name)[0])
            self.assertEqual(meta["source_last"], frames(name)[-1])
            self.assertEqual(len(meta["hashes"]), LENGTH)
            pictures.update(meta["hashes"])
        self.assertEqual(len(pictures), 270)
        for name in ("closecut", "closecut-lyrics"):
            recut = release(name)
            self.assertEqual(recut["inserts"], [list(row) for row in edit.INSERTS])
            self.assertEqual(recut["portraits"], solo["sha256"])
            self.assertEqual(recut["soundtrack"], release("720p")["soundtrack"])
        self.assertEqual(release("closecut-lyrics")["pixel_checks"]["captioned_frames"], 145)
        if (M / "kanpai-cheers-mv-closecut.json").exists():
            alternate = release("mv-closecut")
            self.assertEqual(alternate["insert_sha256"], release("closecut-lyrics")["sha256"])
            self.assertEqual(alternate["soundtrack"], release("mv")["soundtrack"])
            self.assertEqual(alternate["unmodified_frames"], 4794)

    @unittest.skipUnless((M / "kanpai-cheers-pressure.json").exists(), "Needs hand close-ups")
    def test_extreme_wrist_shots_are_on_the_measured_lift(self):
        info = release("pressure")
        self.assertEqual(info["sha256"], edit.digest(M / "kanpai-cheers-pressure.jpg"))
        self.assertEqual(info["tracks_sha256"], edit.digest(M / "cheers-tracks.json"))
        self.assertEqual(info["frames"], 12)
        self.assertEqual(info["order"], list(ORDER))
        all_frames = set()
        for n in ORDER:
            pair = info["rows"][n]
            record = self.tracks[n]
            self.assertLess(max(pair["calibration_px"].values()), 0.01)
            self.assertEqual(pair["side"], record["side"])
            expected = moments(record["normal_N"])
            self.assertEqual(tuple(x["frame"] for x in pair["poses"]), expected)
            load = digits(record["normal_N"])
            self.assertAlmostEqual(pair["increase_pct"], 100 * (max(load) / load[0] - 1), places=2)
            for shot in pair["poses"]:
                i = shot["frame"] - 1
                self.assertEqual(shot["ensemble"], self.film["frames"][i]["sha256"])
                self.assertAlmostEqual(shot["wrist_deg"], record["current"][i][0], places=3)
                self.assertAlmostEqual(shot["fingers_N"], load[i], places=3)
                all_frames.add(shot["exposure"])
        self.assertEqual(len(all_frames), 12)

    @unittest.skipUnless((M / "kanpai-cheers-design.json").exists(), "Needs performed faces")
    def test_design_grid_uses_six_different_references(self):
        info = release("design")
        still = release("cast")
        self.assertEqual(edit.digest(M / "kanpai-cheers-cast.jpg"), still["sha256"])
        self.assertEqual(still["portraits_sha256"], info["portraits_sha256"])
        self.assertEqual(still["design_sha256"], info["design_sha256"])
        self.assertEqual(info["design_sha256"], design.DESIGN_SHA)
        self.assertEqual(info["portraits_sha256"], release("portraits")["sha256"])
        self.assertEqual(info["order"], list(ORDER))
        self.assertEqual([info["frames"], info["fps"], info["audio"]], [270, 12.5, False])
        for i, name in enumerate(ORDER):
            window = info["windows"][name]
            self.assertEqual(still["frames"][name], [ACCENT[name] - 4, ACCENT[name] + 4])
            self.assertEqual(window["source"], [frames(name)[0], frames(name)[-1]])
            self.assertEqual(window["clip"], [1 + LENGTH * i, LENGTH * (i + 1)])
            _, col, row = design.TILES[name]
            self.assertEqual(window["reference"], [512 * col, 512 * row, 512, 512])
            self.assertEqual(window["crop"][2:], [512, 512])

    @unittest.skipUnless((M / "kanpai-cheers-angles.json").exists(), "Needs the reverse views")
    def test_reverse_shots_are_same_tick_camera_moves(self):
        sheet = release("angles")
        self.assertEqual(edit.digest(M / "kanpai-cheers-angles.jpg"), sheet["sha256"])
        portraits = release("portraits")
        self.assertEqual(sheet["order"], list(ORDER))
        self.assertEqual(sheet["columns"], ["portrait", "reverse"])
        for name, r in sheet["rows"].items():
            tick = ACCENT[name] - 4
            self.assertEqual(r["frame"], tick)
            self.assertEqual(r["ensemble"], self.film["frames"][tick - 1]["sha256"])
            idx = tick - frames(name).start
            self.assertEqual(r["portrait"], portraits["sequence"][name]["hashes"][idx])
            self.assertNotEqual(r["reverse"], r["portrait"])
            a, b = [r["cameras"][k] for k in sheet["columns"]]
            distance = np.linalg.norm(np.subtract(a["position_m"], b["position_m"]))
            self.assertGreater(distance, 0.4)
            self.assertAlmostEqual(
                r["wrist_deg"], self.tracks[name]["current"][tick - 1][0], places=3
            )

    @unittest.skipUnless((M / "kanpai-cheers-review.json").exists(), "Needs the mesh package")
    def test_archive_pose_and_wipe(self):
        import zipfile

        info = release("review")
        path = M / "kanpai-cheers-review.zip"
        self.assertEqual(info["renderer_sha256"], edit.digest(M / "grip_raster.cjs"))
        self.assertEqual(info["layout_sha256"], edit.digest(M / "grip_inspector.template"))
        if path.stat().st_size < 1024:
            self.skipTest("Fetch the viewer through Git LFS for mesh validation")
        self.assertEqual(edit.digest(path), info["sha256"])
        with zipfile.ZipFile(path) as z:
            self.assertEqual(z.namelist(), ["kanpai-cheers.html"])
            data = z.read(info["filename"]).split(
                b'<script type="application/json" id="capture">', 1
            )[1]
        model = json.loads(data.split(b"</script>", 1)[0])
        previews = list(model["stage"]) + list(model["earlier"]["stage"])
        for name, a in model["cast"].items():
            self.assertEqual(a["meta"], info["actors"][name])
            self.assertEqual(a["meta"]["pads_sha256"], self.film["settings"]["pads"][name])
            self.assertEqual(a["side_first"], frames(name)[0])
            for k in ("current", "previous", "flexion_deg"):
                self.assertEqual(a[k], self.tracks[name][k])
            previews.extend(a["photos"])
            if model.get("reverse"):
                self.assertEqual(a["reverse_frame"], ACCENT[name] - 4)
                previews.append(a["top"])
        self.assertEqual(len(previews), 2 * 146 + 270 + info["reverse_frames"])
        self.assertEqual(len(previews), len(set(previews)))
        if info["macro_frames"]:
            self.assertEqual(info["macro_frames"], 12)
            self.assertEqual(info["macro_sha256"], edit.digest(M / "cheers_macro.template"))
            pressure = release("pressure")
            photos = set()
            for name, actor in model["cast"].items():
                study = actor["macro"].copy()
                raw = study.pop("images")
                self.assertEqual(study, pressure["rows"][name])
                self.assertEqual(len(raw), 2)
                photos.update(raw)
            self.assertEqual(len(photos), 12)
