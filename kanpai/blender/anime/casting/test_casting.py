"""Fast, headless regression tests. No Blender, network, or video encoder required."""

import json
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from bones import DATA, CHART, bones
import deliver
from deliver import sections, read_ledger, render_sources, take_inputs
import verify
from handpose import flat
from blocking import close_lips
from voice import SCORE
from key_fit import STOP, elevation, seat, linear
from joints import aim, triangle, length, dot, mul
from timeline import CUTS, DURATIONS, TOTAL, FPS
from tracking import CLIP


class Skeleton(unittest.TestCase):
    def test_symmetric_bind(self):
        self.assertEqual(set(CHART), {"Bob", "Pony", "Lead", "Junior", "Senior", "Host"})
        self.assertEqual(len(DATA["bones"]), 51)
        for name in CHART:
            endpoints = {}

            def add(key, p, q, parent=None):
                self.assertNotIn(key, endpoints)
                if parent:
                    self.assertIn(parent, endpoints)
                self.assertGreater(np.linalg.norm(q - p), 0.3)
                endpoints[key] = np.stack((p, q))
                if key.startswith("Finger.") and not parent.startswith("Wrist."):
                    np.testing.assert_allclose(p, endpoints[parent][1], atol=1.0e-5)

            bones(name, add)
            self.assertEqual(set(endpoints), set(DATA["bones"]))
            for k, v in endpoints.items():
                if k.endswith(".L"):
                    np.testing.assert_allclose(
                        v * [-1.0, 1.0, 1.0], endpoints[k[:-1] + "R"], atol=1.0e-5
                    )
            for s in (-1, 1):
                base, hand = flat(name, s)
                self.assertAlmostEqual(np.linalg.det(base), 1.0, places=6)
                self.assertEqual(hand.shape, (5, 4, 3))
                self.assertGreater(length(np.diff(hand, axis=1)).min(), 0.003)

    def test_human_capture(self):
        self.assertEqual(CLIP.shape, (2, 43, 5, 3, 4))
        self.assertTrue(np.isfinite(CLIP).all())
        np.testing.assert_allclose(length(CLIP), 1.0, atol=5.0e-5)
        self.assertTrue((np.ptp(CLIP, axis=1).max(axis=(2, 3)) > 0.005).all())

    def test_skin_and_fitting(self):
        weights = DATA["weights"]
        self.assertTrue(np.all(weights >= 0))
        self.assertLess(DATA["ids"].max(), len(DATA["bones"]))
        self.assertEqual(DATA["ids"].shape, weights.shape)
        np.testing.assert_allclose(weights.sum(axis=1), 1, atol=2.0e-7)
        q = DATA["quads"]
        self.assertEqual(q.shape[1], 4)
        self.assertEqual(np.unique(q).size, len(weights))
        fit = json.loads((D / "data" / "relaxation.json").read_text())
        for name in CHART:
            self.assertEqual(DATA[name].shape, (len(weights), 3))
            self.assertTrue(np.isfinite(DATA[name]).all())
            self.assertLess(fit[name]["fit_error"][-1], fit[name]["bind_error"][-1])

    def test_twobone(self):
        q = np.column_stack([np.linspace(0.04, 1.46, 151), np.zeros((151, 2))])
        pole = np.array([0.0, -1.0, 0.0])
        a, b = 0.311, 0.262
        elbow, wrist = triangle(0.0 * q, q, a, b, pole)
        np.testing.assert_allclose(length(elbow), a, atol=1.0e-6)
        np.testing.assert_allclose(length(wrist - elbow), b, atol=1.0e-6)
        self.assertGreater(dot(elbow, pole).min(), 0.0)
        self.assertLess(length(wrist).max(), a + b)
        self.assertTrue((np.diff(wrist[:, 0]) >= -1.0e-9).all())

    def test_antipode(self):
        p = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
        direction = np.array([[-1.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
        rot = aim(p, direction)
        np.testing.assert_allclose(mul(rot, p), direction, atol=1.0e-12)
        np.testing.assert_allclose(np.linalg.det(rot), 1.0, atol=1.0e-12)


class Keyboard(unittest.TestCase):
    def test_support_under_motion(self):
        # An off-centre fingerprint hits a second switch mid-frame. The
        # first endpoint has already travelled to the lower stop.
        ticks = np.array([0.0, 0.62, 1.0, 1.86, 2.0])
        pads = (
            np.array(
                [[1.0, 1.0, 1.0], [0.0, -1.38, 3.0], [0.7, 0.3, 1.0], [0.7, 0.3, 1.0], [-1.0, 4.0, 9.0]]
            )
            * 1.0e-3
        )
        before = np.zeros((3, 3))
        before[0, 1] = -STOP
        after = seat(ticks, pads, np.zeros(3), before)
        self.assertGreaterEqual((pads - linear(after, ticks)).min(), 0.000198 - 1.0e-10)
        self.assertGreaterEqual(after.min(), -STOP)
        self.assertTrue((after <= before).all())
        np.testing.assert_array_equal(after[:, 2], 0.0)
        self.assertLess(after[1, 1], 0.0)
        self.assertLess(after[-1, 0], 0.0)

    def test_elevation(self):
        ticks = np.arange(49) * 0.125
        g = np.full((len(ticks), 50), 0.005)
        np.testing.assert_array_equal(elevation(ticks, g, 7), 0.0)
        g[15, 4] = -0.0051
        d = elevation(ticks, g, 7)
        self.assertGreaterEqual(d.min(), 0.0)
        self.assertGreater(d[1], 0.0)
        self.assertGreater(d[2], 0.0)
        self.assertLess(d[-1], d[2])
        self.assertGreaterEqual((g + linear(d[:, None], ticks)).min() + STOP, 0.000238 - 1.0e-10)


class Dialogue(unittest.TestCase):
    def test_off_grid_closure(self):
        expected = sum(sum(p == "P" for t, text, p in seq) for seq in SCORE.values())
        self.assertEqual(expected, 15)
        for shot, output in DURATIONS.items():
            for n in (output, output + 7, output + 21):
                times = np.arange(n) * output / (25.0 * n)
                raw = np.ones(n)
                curve, hits = close_lips(shot, 0.0, times, raw, np.ones(n))
                self.assertEqual(len(hits), sum(p == "P" for t, text, p in SCORE[shot]))
                for tick in hits:
                    self.assertAlmostEqual(np.interp(tick / 25.0, times, curve), 0.0, places=6)
                self.assertLessEqual(abs(np.diff(curve) / np.diff(times)).max(), 9.65001)
                self.assertTrue((curve >= 0.0).all() and (curve <= 1.0).all())

    def test_silent_listener(self):
        times = np.arange(118) / 25.0
        raw = np.full(118, 0.17)
        curve, hits = close_lips("19", 0.032, times, raw, np.zeros(118))
        self.assertFalse(hits)
        np.testing.assert_allclose(curve, raw)


class CuttingRoom(unittest.TestCase):
    def test_flat_panels(self):
        book = json.loads((D / "data" / "patterns.json").read_text())
        with np.load(D / "data" / "patterns.npz") as bank:
            self.assertEqual(set(book), set(bank.files))
            self.assertEqual(len(book), 96)
            for name, values in book.items():
                self.assertGreater(values["triangles"], 1)
                self.assertGreater(values["area_m2"], 0.0)
                pts = bank[name]
                self.assertEqual(pts.shape[-1], 2)
                self.assertTrue(np.isfinite(pts).all())
        self.assertEqual({k.split("-")[0] for k in book}, set(CHART) | {"Snow"})

    def test_reel(self):
        self.assertEqual(len(render_sources()), 64)
        self.assertEqual(TOTAL / FPS, 20.92)
        self.assertEqual(sum(map(len, CUTS.values())), 16)
        for shot, n in DURATIONS.items():
            self.assertEqual(CUTS[shot][0], 1)
            self.assertLessEqual(CUTS[shot][-1], n)
            self.assertEqual(CUTS[shot], sorted(set(CUTS[shot])))
            for chunk in (1, 19, 40, 55, 500):
                runs = list(sections(shot, chunk))
                self.assertLessEqual(max(map(len, runs)), chunk)
                self.assertEqual([i for part in runs for i in part], list(range(1, n + 1)))

    def test_revision_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            shots = work / "atelier" / "shots"
            shots.mkdir(parents=True)
            (work / "motion").mkdir()
            with mock.patch.object(deliver, "D", work / "casting"):
                with self.assertRaises(FileNotFoundError):
                    take_inputs(work, "11")
                scene = shots / "11.blend"
                scene.write_bytes(b"layout")
                bob = work / "motion" / "11-Bob.npz"
                bob.write_bytes(b"old")
                original = take_inputs(work, "11")
                (work / "motion" / "19-Bob.npz").write_bytes(b"another shot")
                self.assertEqual(original, take_inputs(work, "11"))
                bob.write_bytes(b"new")
                self.assertNotEqual(original, take_inputs(work, "11"))
                bob.write_bytes(b"old")
                scene.write_bytes(b"moved stool")
                self.assertNotEqual(original, take_inputs(work, "11"))

    def test_changes_ignore_camera_cuts(self):
        z = np.zeros((TOTAL, 2, 2), "f")
        z[32:] = 200.0
        z[40:43] += 17.0
        report = verify.continuity(z)
        self.assertEqual(len(report), 16)
        self.assertEqual(report["11.1"]["max_luma_step"], 0.0)
        self.assertEqual(report["11.2"]["max_change_frame"], 41)
        self.assertEqual(report["11.2"]["max_luma_step"], 17.0)
        self.assertEqual(report["30b.3"]["frames"][1], TOTAL)

    def test_reel_order(self):
        frames = [f"{i:064x}" for i in range(TOTAL)]
        clips = {"A": frames[:21], "B": frames[21:], "master": frames}
        with mock.patch.object(verify, "frame_hashes", side_effect=clips.__getitem__):
            self.assertEqual(len(verify.check_order("master", ["A", "B"])), 64)
            with self.assertRaises(AssertionError):
                verify.check_order("master", ["B", "A"])
            with self.assertRaises(AssertionError):
                verify.check_order("master", ["B"])

    def test_interrupted_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            row = dict(
                row=dict(edit=4, shot="19", w=1920, spp=8, bytes=42, shutter=115.0),
                hair={},
                setup={"Lead": {}},
            )
            (d / "run-000.jsonl").write_text(json.dumps(row) + '\n{"row":')
            frame = d / "19-004.png"
            frame.write_bytes(bytes(23))

            def read(angle=115.0):
                return read_ledger(d, "19", range(1, 21), 1920, 8, angle)

            self.assertEqual(read()[0], {})
            frame.write_bytes(bytes(42))
            self.assertEqual(list(read()[0]), [4])
            with self.assertRaises(AssertionError):
                read(0.0)


if __name__ == "__main__":
    unittest.main()
