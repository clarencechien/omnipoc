"""Local regression tests for the six inserts. No model or cloud access."""

import json
from pathlib import Path
import unittest
import numpy as np
from xr_acting import CHECKS, CUTS, score
from reaction_gpu import add_assets, spans
from reaction_cut import FIRST, FPS, GIRLS, audio_range, common
from spool import digest

HERE = Path(__file__).resolve().parent


class ReactionTest(unittest.TestCase):
    def test_source_and_controls(self):
        data = json.loads((HERE / "xr-curves.json").read_bytes())
        self.assertEqual(data["source"], CHECKS["gnm_openxr_head.npz"])
        self.assertEqual(list(data["actors"]), list(CUTS))
        peaks = []
        for name, (first, last) in CUTS.items():
            commands = score(name)
            self.assertEqual(len(commands), 21)
            for value in commands.values():
                self.assertEqual(value.shape, (102,))
                self.assertTrue(((value >= 0) & (value <= 1)).all())
            controls = data["actors"][name]
            self.assertEqual(len(controls), 15)
            c = np.array(list(controls.values()))
            self.assertEqual(c.shape, (15, 102))
            self.assertTrue(np.isfinite(c).all())
            take = {k: np.array(v[first - 1 : last]) for k, v in controls.items()}
            self.assertTrue(np.any(take["blink"] == 1))
            self.assertGreater(np.ptp(take["asym"]), 0.06)
            self.assertGreater(np.max(abs(take["close_r"] - take["close_l"])), 0.1)
            for side in "lr":
                closed = commands["eyes_closed_" + side] == 1
                self.assertTrue((np.array(controls["close_" + side])[closed] == 1).all())
            self.assertGreater(take["jaw"].max() - take["jaw"][0], 0.35)
            self.assertGreater(take["smile"][-1], take["smile"][0])
            peaks.append(take["jaw"].max())
        self.assertEqual(len(set(peaks)), 6)

    def test_measured_clearances(self):
        report = json.loads((HERE / "xr-geometry.json").read_bytes())
        self.assertEqual(set(report), set(CUTS))
        for name, row in report.items():
            a, b = CUTS[name]
            self.assertEqual(row["source_frames"], [a, b])
            self.assertEqual(row["eyes_tested"], 2 * (b - a + 1))
            self.assertGreater(row["eyes_fully_closed"], 0)
            self.assertLess(row["max_seam_mm"], 0.001)
            self.assertGreater(row["min_open_pupil_clearance_mm"], 0)
            self.assertLess(row["relaxed_lip_gap_mm"], 0.4)
            self.assertFalse(row["lid_or_lip_issues"] or row["glasses"])

    def test_conform(self):
        count = 0
        for name, (a, b) in CUTS.items():
            self.assertEqual(
                [i for start, end in spans(name) for i in range(start, end + 1)],
                list(range(a, b + 1)),
            )
            count += b - a + 1
        self.assertEqual(count, 228)
        self.assertEqual(FIRST + count, 498)
        self.assertIn("atrim=10.8:19.92,", audio_range(count))
        with self.assertRaises(ValueError):
            audio_range(count + 1)
        film = [(name, f) for name, (a, b) in CUTS.items() for f in range(a, b + 1)]
        matched = []
        for name, (i, j, length) in zip(GIRLS, common(), strict=True):
            for f in range(length):
                self.assertEqual(film[j + f], (name, i + f + 1))
                matched.append(i + f + 1)
        self.assertEqual(matched, list(range(11, 97)))

    def test_portrait_assets(self):
        for actor in CUTS:
            files = {"work/motion/11-old.npz": None}
            add_assets(files, Path("/example"), actor)
            packed = sorted(p for p in files if p.endswith(".npz"))
            self.assertEqual(len(packed), 4 if actor in GIRLS else 1)
            self.assertIn("work/motion/11-" + actor + ".npz", packed)
            self.assertFalse(any("gnm" in k or k.endswith((".mp4", ".mp3")) for k in files))
        with self.assertRaises(ValueError):
            add_assets({}, Path("/example"), "../")

    def test_screening_files(self):
        for suffix, count in [("closeups", 228), ("compare", 172)]:
            path = HERE / ("kanpai-xr-" + suffix + ".mp4")
            receipt = json.loads(path.with_suffix(".json").read_bytes())
            self.assertEqual(receipt["fps"], FPS)
            self.assertEqual(receipt["frames"], count)
            if path.is_file() and path.stat().st_size > 200:
                self.assertEqual(digest(path), receipt["sha256"])
            if suffix == "closeups":
                self.assertEqual(list(receipt["cuts"]), list(CUTS))
                for name, cut in receipt["cuts"].items():
                    self.assertEqual(cut["source"], list(CUTS[name]))
                    self.assertEqual(cut["above_50um"], 0)
                    self.assertEqual(cut["spp"], 20)
                upstream = receipt["sha256"]
            else:
                self.assertEqual(receipt["new"], upstream)
                self.assertEqual([tuple(row) for row in receipt["clock"]], common())
