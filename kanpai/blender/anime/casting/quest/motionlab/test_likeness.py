"""Offline checks for the second, camera-matched portrait reel."""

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
    def test_asset_scope(self):
        for who in CUTS:
            files = {}
            add_assets(files, Path("/empty"), who)
            self.assertEqual(sum(k.endswith("/likeness.py") for k in files), 1)
            self.assertFalse(any("closeups" in k or "gnm" in k for k in files))
            for p, src in files.items():
                if p.startswith("kanpai/"):
                    self.assertTrue(src.is_file())

    def test_closed_eyes_and_lips(self):
        report = read("likeness-geometry")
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
        report = read("likeness-groom")
        self.assertEqual(set(report), {"Bob", "Pony"})
        for name, row in report.items():
            self.assertEqual(row["source"], list(CUTS[name]))
            self.assertGreater(row["minimum_face_triangles"], 10000)
            self.assertGreater(row["strands"], 10000)
            self.assertGreater(row["bound"], 0)
            self.assertEqual(row["intersections"], [])
            for group in ["Face framing"] + (["High pony"] if name == "Pony" else ["Cheek curls"]):
                d = row["diameters"][group]
                self.assertGreater(d["sections"], 50)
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
        movie = HERE / "kanpai-likeness-closeups.mp4"
        if not movie.exists() or movie.stat().st_size < 200:
            self.skipTest("Check out the LFS reel to build the offline review")
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "test.html"
            bundle(HERE, dest, likeness=True)
            page = dest.read_text()
            self.assertEqual(page.count('src="data:image/jpeg;base64,'), 5)
            self.assertEqual(page.count('src="data:video/mp4;base64,'), 1)
            self.assertEqual(page.count('src="'), 6)
            self.assertNotIn('"ACTORS"', page)
            self.assertNotIn("<!-- TURN_SHEET -->", page)
            self.assertIn("五角度對照", page)
            actors = json.loads(page.split("const people=", 1)[1].split(", el=", 1)[0])
            self.assertEqual([row["name"] for row in actors], [v[0] for v in VIEWS.values()])
            self.assertEqual(sum(row["hi"] - row["lo"] + 1 for row in actors), COUNT)
            with self.assertRaises(ValueError):
                bundle(HERE, dest, likeness=True)

    def test_cameras(self):
        previous = read("kanpai-xr-closeups")
        film = read("kanpai-likeness-closeups")
        ab = read("kanpai-likeness-compare")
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
            f = HERE / ("kanpai-likeness-" + suffix + ".mp4")
            if f.is_file() and f.stat().st_size > 200:
                self.assertEqual(digest(f), row["sha256"])
