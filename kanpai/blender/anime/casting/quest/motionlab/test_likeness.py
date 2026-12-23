"""Offline checks for the camera-matched portrait reels."""

import json
from pathlib import Path
import tempfile
import unittest
from likeness_compare import COUNT, VIEWS
from reaction_cut import CUTS, FPS, digest
from reaction_gpu import add_assets
from portrait_review import MARKS, bundle

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / (name + ".json")).read_bytes())


class LikenessTests(unittest.TestCase):
    revision = "likeness"
    prior = "xr"
    extra_movie = False

    def test_asset_scope(self):
        for who in CUTS:
            files = {}
            add_assets(files, Path("/empty"), who)
            self.assertEqual(sum(k.endswith("/likeness.py") for k in files), 1)
            self.assertEqual(sum(k.endswith("/refinement.py") for k in files), 1)
            self.assertFalse(any("closeups" in k or "gnm" in k for k in files))
            for p, src in files.items():
                if p.startswith("kanpai/"):
                    self.assertTrue(src.is_file())

    def test_closed_eyes_and_lips(self):
        report = read(self.revision + "-geometry")
        self.assertEqual(set(report), set(CUTS))
        for who, row in report.items():
            a, b = CUTS[who]
            self.assertEqual(row["source_frames"], [a, b])
            self.assertEqual(row["eyes_tested"], 2 * (b - a + 1))
            self.assertGreater(row["eyes_fully_closed"], 0)
            self.assertLess(row["max_seam_mm"], 0.001)
            self.assertLess(row["relaxed_lip_gap_mm"], 0.40)
            self.assertGreater(row["min_open_pupil_clearance_mm"], 0)
            self.assertEqual(row["glasses"], [])
            self.assertEqual(row["lid_or_lip_issues"], [])

    def test_shells(self):
        report = read(self.revision + "-groom")
        self.assertEqual(set(report), {"Bob", "Pony"})
        for name, row in report.items():
            self.assertEqual(row["source"], list(CUTS[name]))
            self.assertGreater(row["minimum_face_triangles"], 10000)
            self.assertGreater(row["strands"], 10000)
            self.assertGreater(row["bound"], 0)
            self.assertEqual(row["intersections"], [])
            for group in ["Face framing"] + (["High pony"] if name == "Pony" else ["Cheek curls"]):
                d = row["diameters"][group]
                minimum = (
                    30
                    if self.revision == "refined" and name == "Pony" and group == "Face framing"
                    else 50
                )
                self.assertGreater(d["sections"], minimum)
                self.assertLess(d["now_mm"], d["before_mm"])
                self.assertGreater(d["now_mm"], 0.6 * d["before_mm"])

    def test_framing(self):
        self.assertEqual(list(VIEWS), list(CUTS))
        for name, (label, x, y, _) in VIEWS.items():
            self.assertEqual(label, MARKS[name][0])
            self.assertTrue(0 <= x <= 640 and 0 <= y <= 120)
            self.assertEqual((x % 2, y % 2), (0, 0))
            self.assertLess(abs(x + 320 - MARKS[name][2]), 42)
        self.assertEqual(COUNT, 228)

    def test_review(self):
        # The HTML should be usable as a single file after it leaves the checkout.
        movie = HERE / f"kanpai-{self.revision}-closeups.mp4"
        if self.extra_movie:
            prior = HERE / f"kanpai-{self.prior}-closeups.mp4"
            if not prior.exists() or prior.stat().st_size < 200:
                self.skipTest("Check out the previous reel to enable matched motion")
        if not movie.exists() or movie.stat().st_size < 200:
            self.skipTest("Check out the LFS reel to build the offline review")
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "test.html"
            bundle(HERE, dest, **{self.revision: True})
            page = dest.read_text()
            self.assertEqual(page.count('src="data:image/jpeg;base64,'), 5)
            self.assertEqual(page.count('src="data:video/mp4;base64,'), 1 + int(self.extra_movie))
            self.assertEqual(page.count('src="'), 6 + int(self.extra_movie))
            self.assertNotIn('"ACTORS"', page)
            self.assertNotIn("<!-- TURN_SHEET -->", page)
            self.assertIn("五角度對照", page)
            self.assertEqual('id="previousClip"' in page, self.extra_movie)
            self.assertEqual('id="switchFilm"' in page, self.extra_movie)
            actors = json.loads(page.split("const people=", 1)[1].split(", el=", 1)[0])
            self.assertEqual([row["name"] for row in actors], [v[0] for v in VIEWS.values()])
            self.assertEqual(sum(row["hi"] - row["lo"] + 1 for row in actors), COUNT)
            with self.assertRaises(ValueError):
                bundle(HERE, dest, **{self.revision: True})

    def test_cameras(self):
        previous = read(f"kanpai-{self.prior}-closeups")
        film = read(f"kanpai-{self.revision}-closeups")
        ab = read(f"kanpai-{self.revision}-compare")
        self.assertEqual(ab["new"], film["sha256"])
        self.assertEqual(ab["old"], previous["sha256"])
        self.assertEqual(ab["views"], {n: list(v) for n, v in VIEWS.items()})
        self.assertEqual(film["sound"], previous["sound"])
        self.assertEqual(film["music_end_exclusive"] - film["music_start_frame"], COUNT)
        self.assertEqual(list(film["cuts"]), list(CUTS))
        for name, cut in film["cuts"].items():
            old = previous["cuts"][name]
            for key in ["spp", "first", "last", "source"]:
                self.assertEqual(cut[key], old[key])
            self.assertNotEqual(old["bundle"], cut["bundle"])
            self.assertFalse(set(old["parts"]) & set(cut["parts"]))
            self.assertGreater(cut["hair_pairs"], 0)
            self.assertEqual(cut["above_50um"], 0)
        self.assertEqual(len(ab["worst_mean_luma_error"]), 2)
        self.assertLess(max(ab["worst_mean_luma_error"]), 2)
        for suffix, row, count in (("closeups", film, COUNT), ("compare", ab, 2 * COUNT)):
            self.assertEqual((row["fps"], row["frames"]), (FPS, count))
            f = HERE / (f"kanpai-{self.revision}-" + suffix + ".mp4")
            if f.is_file() and f.stat().st_size > 200:
                self.assertEqual(digest(f), row["sha256"])


class RefinedTests(LikenessTests):
    revision = "refined"
    prior = "likeness"
    extra_movie = True

    def test_side_locks(self):
        groom = read("refined-groom")
        for actor, groups in [
            ("Bob", ("Cheek curls", "Temple ends", "Coiffure")),
            ("Pony", ("Loose part", "High pony", "Coiffure")),
        ]:
            for tag in groups:
                row = groom[actor]["diameters"][tag]
                self.assertGreater(row["sections"], 250)
                self.assertLess(row["now_mm"], row["before_mm"] * 0.9)

    def test_design_cut(self):
        from design_cut import coords, NOTES

        film = read("kanpai-refined-closeups")
        design = read("kanpai-refined-design")
        self.assertEqual(set(NOTES), set(CUTS))
        self.assertEqual(design["movie"], film["sha256"])
        self.assertEqual(design["cast"], digest(HERE / "kanpai-refined-cast.jpg"))
        self.assertEqual((design["fps"], design["frames"]), (FPS, 2 * COUNT))
        self.assertEqual(len(design["worst_mean_luma_error"]), 3)
        self.assertLess(max(design["worst_mean_luma_error"]), 2)
        self.assertEqual(
            {coords(a) for a in CUTS}, {(x, y) for x in (221, 936, 1651) for y in (207, 1725)}
        )
        movie = HERE / "kanpai-refined-design.mp4"
        if movie.exists() and movie.stat().st_size > 200:
            self.assertEqual(digest(movie), design["sha256"])
