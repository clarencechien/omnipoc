"""Offline guards for the lab extensions. Requires the Casting checkout, not upstream files."""

from pathlib import Path
from zipfile import ZipFile
import base64
import hashlib
import html
import json
import tempfile
import unittest
from unittest import mock
import numpy as np

from field import delta
from fingers import fit, CHART
import sources


class AdapterTest(unittest.TestCase):
    def test_single_source(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            file = root / "lock.json"
            file.write_text(
                json.dumps(
                    [
                        dict(repository="local/missing", files={"file": "a" * 64}),
                        dict(repository="local/handcraft", files={}),
                    ]
                )
            )
            with mock.patch.object(sources, "LOCK", file), mock.patch.object(
                sources, "urlopen"
            ) as request:
                self.assertEqual(list(sources.verify(root, only=["handcraft"])), ["handcraft"])
                with self.assertRaises(ValueError):
                    sources.verify(root, only=["bad"])
                request.assert_not_called()

    def test_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "dummy").mkdir()
            (root / "dummy/file").write_bytes(b"corrupt")
            path = root / "lock.json"
            path.write_text(json.dumps([dict(repository="local/dummy", files={"file": "a" * 64})]))
            with mock.patch.object(sources, "LOCK", path), mock.patch.object(
                sources, "urlopen"
            ) as request:
                with self.assertRaisesRegex(ValueError, "changed"):
                    sources.verify(root, fetch=True)
                request.assert_not_called()

    def test_segment_lengths(self):
        rays = np.random.default_rng(12).normal(size=(5, 5, 3, 3))
        rays /= np.linalg.norm(rays, axis=3, keepdims=True)
        for name in CHART:
            for side in ("l", "r"):
                h = fit(name, side, rays)
                segments = np.diff(h.paths, axis=2)
                length = np.linalg.norm(segments, axis=3)
                self.assertTrue(np.allclose(length, np.linalg.norm(np.diff(h.p, axis=1), axis=2)))
                self.assertTrue(np.allclose(h.paths[:, :, 0], h.p[:, 0]))
                self.assertTrue(np.allclose(segments / length[:, :, :, None], rays))

    def test_protected_joints_and_neck(self):
        x = np.array([[0.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 0.0, 1.4], [0.0, 0.0, 1.2]])
        field = dict(
            anchors=x[1:2],
            bounds=[0.78, 1.31],
            limit=0.009,
            centres=x[3:],
            sigma=np.array([0.18]),
            weight=np.array([[1.0, 1.0, 0.0]]),
        )
        d = delta(x, field)
        np.testing.assert_array_equal(d[:3], np.zeros_like(d[:3]))
        self.assertAlmostEqual(np.linalg.norm(d[3]), 0.009)

    def test_reports(self):
        file = Path(__file__).with_name("results.json")
        if not file.exists():
            self.skipTest("No published trial yet")
        summary = json.loads(file.read_bytes())
        info = summary["handcraft"]
        self.assertEqual((info["actions"], info["fittings"], info["fps"]), (64, 768, 25))
        self.assertEqual(set(summary["actors"]), set(CHART))
        for row in summary["actors"].values():
            hair = row["mesh2hair"]
            self.assertTrue(0 < hair["bound"] <= hair["length_pass"] <= hair["traced"])
            body = row["charbaby"]
            self.assertEqual(
                body["passes_all"], all(a <= b for a, b in body["upper_body_iou"].values())
            )
            self.assertEqual(body["max_anchor_shift_mm"], 0.0)
        self.assertEqual(set(summary["gesture"]), {"Bob", "Pony"})
        for take in summary["gesture"].values():
            self.assertEqual((take["changed_bones"], take["frames"]), (15, 102))
            self.assertEqual(take["events"], [])
            self.assertEqual(take["arms_block_eye"], [])

    def test_postsolve_wardrobe(self):
        rows = json.loads(Path(__file__).with_name("costume.json").read_bytes())
        self.assertEqual(set(rows), {"Bob", "Pony"})
        for name, row in rows.items():
            self.assertFalse(row["base"])
            self.assertEqual((row["frames"], row["events"]), (102, {}))
            self.assertIn("Smocked cuff.R" if name == "Bob" else "Smocked cuff.L", row["surfaces"])
            self.assertEqual(len(row["lining"]), 4)
            self.assertEqual(
                row["pairs"], 2 * row["frames"] * (len(row["lining"]) + len(row["surfaces"]))
            )

    def test_offline_catalog(self):
        page = Path(__file__).with_name("hands.html").read_text()
        raw = page.split('<script type="application/json" id="data">')[1].split("</script>")[0]
        data = json.loads(raw)
        self.assertEqual(set(data["rigs"]), set(CHART))
        self.assertEqual(len({c["key"] for c in data["clips"]}), 64)
        self.assertEqual(sum(c["n"] for c in data["clips"]), 4814)
        self.assertIn("Copyright (c) 2026 Kevin Ngo", html.unescape(page))
        self.assertNotIn("<script src=", page)
        for clip in data["clips"]:
            self.assertTrue(
                all(0 <= i < clip["n"] and label and ref for i, label, ref in clip["beats"])
            )
            for side in ("l", "r"):
                buf = base64.b64decode(clip[side], validate=True)
                v = np.frombuffer(buf, "<i2").astype(float).reshape(clip["n"], 5, 3, 3)
                self.assertLess(np.max(abs(np.linalg.norm(v, axis=3) - 32767)), 1)

    def test_published_crops(self):
        from isolate import measure, PEAKS

        folder = Path(__file__).resolve().parent
        report = measure(folder / "isolation.png", list(PEAKS))
        self.assertEqual(report, json.loads((folder / "isolation.json").read_bytes()))
        for k, actor in report["actors"].items():
            self.assertEqual(actor["frame"], PEAKS[k][0])
            for row in actor["regions"].values():
                self.assertGreater(row["mean_absolute_rgb"], 0)
                self.assertLessEqual(row["peak_channel"], 255)

    def test_offline_lesson(self):
        from lesson import CHAPTER, EXTRAS, LAB, lesson, read
        from spool import digest

        with ZipFile(LAB / "lesson.zip") as package:
            self.assertCountEqual(package.namelist(), ["index.html", CHAPTER, *EXTRAS])
            self.assertEqual(
                hashlib.sha256(package.read(CHAPTER)).hexdigest(), read("in-context.json")["sha256"]
            )
            for name in EXTRAS:
                self.assertEqual(package.read(name), (LAB / name).read_bytes())
            page = package.read("index.html")
        marker = b'<script id="data" type="application/json">'
        data = json.loads(page.split(marker)[1].split(b"</script>")[0])
        self.assertEqual((data["frames"], data["fps"]), (102, 25))
        self.assertEqual([(c["id"], c["tick"]) for c in data["clips"]], [("Bob", 36), ("Pony", 61)])
        self.assertEqual(data["motion"], read("motion.json"))
        self.assertNotIn(b"<script src=", page)
        self.assertNotIn(b"@@LESSON@@", page)
        summary = read("side-by-side.json")
        for stem, half in (("original", "left"), ("welcome", "right")):
            state = read(stem + ".json")
            self.assertEqual(summary[half], state["sha256"])
            self.assertEqual(summary["soundtrack"], state["soundtrack"])
            self.assertEqual((state["frames"], state["first_pony_frame"]), (102, 49))
        # The test also runs when the checkout has only LFS pointers.
        with tempfile.TemporaryDirectory() as folder:
            movie = Path(folder) / "pair.mp4"
            prefix, encoded = data["video"].split(",", 1)
            self.assertEqual(prefix, "data:video/mp4;base64")
            movie.write_bytes(base64.b64decode(encoded, validate=True))
            self.assertEqual(digest(movie), summary["sha256"])
            self.assertEqual(lesson(movie), page)

    def test_control_isolation(self):
        from isolate import PEAKS, LOOKS

        rows = json.loads(Path(__file__).with_name("controls.json").read_bytes())
        for who, (frame, _) in PEAKS.items():
            actor = rows[who]
            self.assertEqual((actor["frames"], actor["peak"]), (102, frame))
            variants = actor["variants"]
            self.assertEqual(set(variants), set(LOOKS) | {"base"})
            base = variants["base"]["at_peak"]
            full = variants["takes"]["at_peak"]
            for k in ("mesh2hair", "charbaby"):
                self.assertEqual(variants[k], variants["base"])
            self.assertEqual(variants["handcraft"]["finger_joints"], 15)
            self.assertFalse(variants["handcraft"]["face_channels"])
            self.assertEqual(variants["humanoit"]["at_peak"]["jaw"], base["jaw"])
            self.assertEqual(variants["laugh"]["at_peak"]["blink"], base["blink"])
            self.assertEqual(variants["humanoit"]["at_peak"]["blink"], full["blink"])
            self.assertEqual(variants["laugh"]["at_peak"]["jaw"], full["jaw"])
            self.assertGreater(full["thumb_to_index_mm"], base["thumb_to_index_mm"])
            self.assertGreater(full["blink"], base["blink"])
            self.assertGreater(full["jaw"], base["jaw"])

    def test_actor_cut_and_timing(self):
        from curves import timing, read

        controls = read("controls.json")
        curves = timing(controls)
        self.assertEqual((curves["frames"], curves["fps"], curves["first_pony_frame"]), (102, 25, 49))
        for who, peaks in (("Bob", (30, 40, 42)), ("Pony", (58, 63, 61))):
            track = curves["actors"][who]
            for field, expected in zip(("thumb_to_index_mm", "cheek", "jaw"), peaks):
                series = track["takes"][field]
                self.assertEqual(track["first"] + int(np.argmax(series)), expected)
        curves["actors"]["Pony"]["takes"]["blink"].pop()
        with mock.patch("curves.read", return_value=curves):
            with self.assertRaisesRegex(ValueError, "Wrong samples"):
                timing(controls)

    def test_alternate_chapter(self):
        from curves import read
        from recut import FIRST, LAST, TAG
        from score import LENGTH

        master = read("../kanpai-quest-3d.json")
        take = read("welcome.json")
        alt = read("alternate.json")
        small = read("kanpai-quest-3d-alt-small.json")
        self.assertFalse(take["reference"])
        self.assertEqual((take["shots"], take["frames"]), ([TAG], LENGTH[TAG]))
        self.assertEqual(take["first_pony_frame"], 49)
        self.assertEqual([(e[0], e[1]) for e in take["events"]], [(49, "cut")])
        for key in ("shots", "frames", "soundtrack", "cues"):
            self.assertEqual(master[key], alt[key])
        def keep(movie):
            return [s for s in movie["sources"] if s["shot"] != TAG]

        self.assertEqual(keep(master), keep(alt))
        extra = alt["alternate"]
        self.assertEqual(extra["untouched_chapter_frames"], sum(s["frames"] for s in keep(master)))
        self.assertEqual(extra["insert_frames_inclusive"], [FIRST, LAST])
        self.assertEqual((FIRST, LAST), (20, 72))
        self.assertLessEqual(extra["max_frame_mean_luma_error_192x108"], 3.0)
        self.assertEqual(extra["original"], master["sha256"])
        self.assertEqual(extra["welcome"], take["sha256"])
        clip = read("in-context.json")
        self.assertEqual((clip["frames"], clip["shots"]), (take["frames"], [TAG]))
        self.assertEqual(clip["original"], master["sha256"])
        self.assertEqual(clip["welcome"], take["sha256"])
        self.assertEqual(clip["alternate"], alt["sha256"])
        self.assertEqual(clip["soundtrack"], take["soundtrack"])
        self.assertEqual(small["source_sha256"], alt["sha256"])
        self.assertLess(small["bytes"], 50_000_000)
        self.assertEqual(small["chapters"], len(master["shots"]))
        for key in ("frames", "soundtrack", "cues"):
            self.assertEqual(master[key], small[key])

    def test_reject_wrong_chapter(self):
        from recut import locked_chapter
        from curves import read

        data = read("in-context.json")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "replaced.mp4"
            path.write_bytes(b"unrelated movie")
            path.with_suffix(".json").write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "does not match"):
                locked_chapter(path, data["original"], data["welcome"], data["soundtrack"])

    def test_refuse_incomplete_or_mixed_cut(self):
        from cut import cut

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            dest = path / "out.mp4"
            (path / "Bob").mkdir()
            with self.assertRaises(FileNotFoundError):
                cut(path, dest)
            (path / "Bob" / "0001.json").write_text(
                json.dumps(dict(base=True, spp=16, hair=dict(Bob={})))
            )
            with self.assertRaisesRegex(ValueError, "Review Bob 1"):
                cut(path, dest)
            (path / "Bob" / "0001.json").write_text(
                json.dumps(dict(base=False, only="humanoit", spp=16, hair=dict(Bob={})))
            )
            with self.assertRaisesRegex(ValueError, "Review Bob 1"):
                cut(path, dest)
            self.assertFalse(dest.exists())


if __name__ == "__main__":
    unittest.main()
