"""Offline guards for the lab extensions. Requires the Casting checkout, not upstream files."""

from pathlib import Path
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


if __name__ == "__main__":
    unittest.main()
