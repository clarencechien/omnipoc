"""The waist trim follows a continuous support on both sides of the coat."""

import unittest
from types import SimpleNamespace

import numpy as np

from score import LENGTH
import sweep_pocket as pocket
import sweep_pocket_check as audit


class PocketTests(unittest.TestCase):
    def test_draft_turned_corners_and_straight_grain(self):
        r, c = np.indices((97, 98))
        u, v = np.indices((17, 36))
        rx = 68 + u * 0.68 - 0.91 * (u / 16) ** 6 * np.cos(np.pi * v / 35) ** 8
        cx = 8 + v * 0.63 + 0.013 * u
        for side in [1.0, -1.0]:
            rest = np.stack((side * c / 98.0, -0.12 + 0 * c, -r / 97.0), axis=-1)
            panel = np.stack((side * cx / 98.0, -0.125 + 0 * cx, -rx / 97.0), axis=-1)
            rr, cc = pocket.pattern(rest, panel)
            np.testing.assert_allclose(rr, rx, atol=1.0e-9)
            np.testing.assert_allclose(cc, cx, atol=1.0e-9)
            # Both edges stay attached when the cloth moves with the lap.
            grid = np.stack((rest, rest + np.array([0.11, 0.04, -0.02])))
            output = pocket.sample(grid, rr, cc)
            np.testing.assert_allclose(output[0], panel + [0, 0.005, 0], atol=1.0e-8)
            np.testing.assert_allclose(output[1], panel + [0.11, 0.045, -0.02], atol=1.0e-8)
            with self.assertRaises(ValueError):
                pocket.pattern(rest, panel[:, ::-1])

    def test_tube_section_is_circular(self):
        from pathlib import Path
        import sys
        from unittest.mock import patch

        with patch.object(sys, "path", [str(Path(__file__).resolve().parents[2]), *sys.path]):
            path = np.zeros((3, 36, 3))
            path[:, :, 0] = np.linspace(-0.23, 0.08, 36)
            normal = np.zeros_like(path)
            normal[..., 1] = -1.0
            tube = pocket.piping(path, normal, 0.0018)
        np.testing.assert_allclose(tube.mean(axis=2), path, atol=1.0e-8)
        np.testing.assert_allclose(
            np.linalg.norm(tube - path[:, :, None], axis=-1), 0.0018, atol=1.0e-8
        )

    def setUp(self):
        self.takes = {k: dict(settings=[dict(pockets=pocket.REVISION)]) for k in pocket.CAST}
        poses = {}
        for k, names in pocket.CAST.items():
            poses[k] = {}
            for name in names:
                poses[k][name] = {
                    "previous": [[i, [1] * 7, [1] * 7] for i in audit.BASELINE[k]],
                    "revised": [[i, [0] * 7, [0] * 7] for i in range(1, LENGTH[k] + 1)],
                }
        self.doc = dict(version=pocket.REVISION, metrics=list(audit.METRICS), poses=poses)

    def test_all_three_costumes_match_the_take(self):
        self.assertEqual(audit.check(self.doc), 698)
        self.assertIn("698", audit.require(self.takes, self.doc))
        for shot, names in pocket.CAST.items():
            cast = {who: SimpleNamespace(waist_pockets=pocket.REVISION) for who in names}
            self.assertEqual(pocket.verify(shot, cast), pocket.REVISION)
            del cast["Lead"].waist_pockets
            with self.assertRaises(ValueError):
                pocket.verify(shot, cast)
        self.takes["04"]["settings"].append({})
        with self.assertRaises(ValueError):
            audit.require(self.takes, self.doc)

    def test_both_pockets_and_layers_even_when_off_screen(self):
        row = self.doc["poses"]["15"]["Senior"]["revised"][36]
        for i in range(len(audit.METRICS)):
            for side in (1, 2):
                row[side][i] = 2
                with self.assertRaises(ValueError):
                    audit.check(self.doc)
                row[side][i] = 0
        self.doc["poses"]["04"]["Lead"]["revised"].pop(50)
        with self.assertRaises(ValueError):
            audit.check(self.doc)


if __name__ == "__main__":
    unittest.main()
