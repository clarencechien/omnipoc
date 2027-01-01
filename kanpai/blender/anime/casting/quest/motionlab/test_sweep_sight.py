import json
from pathlib import Path
import unittest

import numpy as np

import sweep_sight as sight
import sweep_seam as trim
import sweep_clinic


class FramingTests(unittest.TestCase):
    def test_both_clinic_angles_and_the_seam_share_the_final_poses(self):
        def read(key):
            return json.loads(Path(__file__).with_name(f"kanpai-sweep-{key}.json").read_bytes())

        data = read("seam")
        lens = read("sight")
        take = {"settings": [dict(reaction=sweep_clinic.settings())]}
        self.assertTrue(trim.require(take, data, lens))
        with self.assertRaises(ValueError):
            trim.require({"settings": [dict(reaction={})]}, data, lens)
        for ix, j, v in [(20, 0, 20), (64, 1, 0), (44, 2, 10), (52, 3, 1), (72, 4, 0)]:
            orig = data["rows"][ix][j]
            data["rows"][ix][j] = v
            with self.assertRaises(ValueError):
                trim.check(data)
            data["rows"][ix][j] = orig
        lens["rows"][10][-1] += 0.1
        with self.assertRaises(ValueError):
            trim.require(take, data, lens)

    def test_interleave_two_different_sewing_edges(self):
        a = np.linspace(-np.pi, np.pi, 68, endpoint=False)
        b = np.linspace(-np.pi, np.pi, 96, endpoint=False) + 0.01
        sleeve = np.column_stack([np.cos(a), np.sin(a), np.ones_like(a)])
        coat = np.column_stack([np.cos(b), np.sin(b), np.zeros_like(b)])
        x, y = np.split(trim.seam((a, sleeve), (b, coat)), 2)
        for q, points in [(x, sleeve), (y, coat)]:
            for point in points:
                self.assertLess(np.linalg.norm(q - point, axis=1).min(), 1e-6)
        self.assertLess(np.linalg.norm(x[:, :2] - y[:, :2], axis=1).max(), 0.002)
        with self.assertRaises(ValueError):
            trim.seam((a[::-1], sleeve), (b, coat))

    def test_require_the_measured_lens_and_the_real_framing(self):
        data = json.loads(Path(sight.__file__).with_name("kanpai-sweep-sight.json").read_bytes())
        take = {"count": 116, "settings": [dict(reaction=sweep_clinic.settings())]}
        self.assertTrue(sight.require(take, data))
        take["settings"][0]["reaction"]["camera"] = sight.FIRST
        with self.assertRaises(ValueError):
            sight.require(take, data)
        self.assertEqual(len(data["rows"]), 67)
        for ix, j, v in [(23, 0, 26), (34, 2, 5.0), (34, 3, 2), (2, 4, 1)]:
            orig = data["rows"][ix][j]
            data["rows"][ix][j] = v
            with self.assertRaises(ValueError):
                sight.check(data)
            data["rows"][ix][j] = orig
