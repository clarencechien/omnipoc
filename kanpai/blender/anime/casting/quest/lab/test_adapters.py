"""Offline guards for the lab extensions. Requires the Casting checkout, not upstream files."""

from pathlib import Path
import base64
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
