"""Check the doctor's hanging instrument with the report arm up or down."""

import json
from pathlib import Path
import unittest
import numpy as np

import sweep_scope as scope
import sweep_clinic


class RestingScopeTests(unittest.TestCase):
    def test_slide_the_chest_piece_without_stretching_the_hose(self):
        paths = np.array([scope.path(tick) for tick in range(1, 117)])
        lengths = np.linalg.norm(np.diff(paths, axis=1), axis=-1).sum(axis=1)
        self.assertLess(np.ptp(lengths), 0.2)
        self.assertGreater(np.ptp(paths[:, -1, 2]), 40.0)
        self.assertLess(np.max(np.linalg.norm(np.diff(paths, axis=0), axis=-1)), 2.2)
        self.assertLess(np.max(np.linalg.norm(np.diff(paths, n=2, axis=0), axis=-1)), 0.6)
        for n in [1, 27, 50, 81, 112]:
            joints = scope.branches(n)
            for start in joints[:, 0]:
                np.testing.assert_allclose(start, paths[n - 1, 0])
        for bad in (0, 117):
            with self.assertRaises(ValueError):
                scope.path(bad)

    def test_cross_section_and_smooth_bends_around_the_collar(self):
        for tick in (1, 41, 88, 116):
            q = scope.path(tick)
            tube = scope.tubing(q, 5.5, samples=True) * 1000
            np.testing.assert_allclose(np.linalg.norm(tube - q[:, None], axis=-1), 5.5)
            radius = tube[:, 0] - q
            self.assertGreater(np.min(np.sum(radius[1:] * radius[:-1], axis=1)), 0.0)
        with self.assertRaises(ValueError):
            scope.hermite([[1, 2, 3], [1, 2, 3]])

    def test_keep_a_crossing_even_when_all_three_vertices_are_outside(self):
        box = np.array([[-1, -1, -1], [1, 1, 1]])
        v = np.array([[-3, -2, 0], [0, 4, 0], [2, -5, 0], [0, 7, 0], [0, 6, 1]])
        f = np.array([[0, 1, 2], [1, 3, 4]])
        q, t = scope.bound(v, f, box)
        np.testing.assert_array_equal(q[t], v[f[:1]])
        self.assertIsNone(scope.bound(v, f[1:], box))

    def test_reject_the_old_pose_a_missing_insert_or_a_hidden_contact(self):
        data = json.loads(Path(scope.__file__).with_name("kanpai-sweep-scope.json").read_bytes())
        take = {"count": 116, "settings": [dict(reaction=sweep_clinic.settings())]}
        self.assertTrue(scope.require(take, data))
        take["settings"].append({"reaction": {"instrument": "old"}})
        with self.assertRaises(ValueError):
            scope.require(take, data)
        self.assertGreater(data["rows"][-1][1], 0)
        for row, column, value in [
            (115, 1, 0),
            (41, 4, 2),
            (35, 2, 3),
            (55, 5, 0),
            (21, 6, 0),
            (30, 0, 50),
        ]:
            original = data["rows"][row][column]
            data["rows"][row][column] = value
            with self.assertRaises(ValueError):
                scope.check(data)
            data["rows"][row][column] = original
        data["rows"].pop(34)
        with self.assertRaises(ValueError):
            scope.check(data)
