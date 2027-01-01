from collections import Counter
import unittest
import numpy as np

import sweep_towel as cloth


class Cotton(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q, cls.faces, cls.dye = cloth.fold()

    def test_one_closed_strip_with_two_turns(self):
        edges = Counter((a, b) for face in self.faces for a, b in zip(face, face[1:] + face[:1]))
        self.assertTrue(all(a != b and c == 1 and edges[b, a] == 1 for (a, b), c in edges.items()))
        self.assertEqual(len(self.q) - len(edges) // 2 + len(self.faces), 2)
        self.assertGreater(len(self.dye), 0)
        self.assertTrue(set(self.dye) < set(range(len(self.faces))))
        self.assertAlmostEqual(self.q[:, 2].min(), cloth.FLOOR)
        self.assertAlmostEqual(self.q[:, 2].max(), cloth.HIGH)
        # A vertical line through the middle meets both sides of all
        # three plies. A stack of ellipsoids does not share this topology.
        core = self.q[np.linalg.norm(self.q[:, :2], axis=1) < 4.5]
        z = np.unique(np.round(core[:, 2], 3))
        self.assertEqual(len(z), 6)
        self.assertTrue(np.all(np.diff(z) > 1))

    def test_compression_follows_the_hand_not_the_previous_frame(self):
        q = self.q
        base = q.copy()
        palm = np.array([[x, y, 9.0] for x in range(-49, -10, 4) for y in range(-17, 18, 4)])
        start = cloth.press(q, palm, 0.84)
        end = cloth.press(q, palm + [58, 0, 0], -0.84)
        np.testing.assert_array_equal(q, base)
        np.testing.assert_array_equal(start, cloth.press(q, palm, 0.84))

        def peak(mesh, c):
            return mesh[np.linalg.norm(mesh[:, :2] - [c, 0], axis=1) < 7, 2].max()

        self.assertLess(peak(start, -30), 9)
        self.assertLess(peak(end, 28), 9)
        self.assertGreater(peak(end, -30), 13)
        self.assertGreater(peak(start, 28), 13)
        for pts in (start, end):
            self.assertAlmostEqual(pts[:, 2].min(), cloth.FLOOR)
            self.assertTrue(np.isfinite(pts).all())
            self.assertTrue(np.allclose(pts[base[:, 2] == cloth.FLOOR, 2], cloth.FLOOR))

    def test_fourth_glass_clears_the_front_corner_without_exposing_the_thumb(self):
        # The evaluated foot in the towel frame at 08/36 projects to a
        # disk of radius 54.7 mm. The full scene check also tests faces.
        for velocity in (-1.0, 0.0, 1.0):
            q = cloth.press(self.q, np.array([[-37, 0, 8.5]]), velocity)
            d = np.linalg.norm(q[:, :2] - [141.6, -122.6], axis=1)
            self.assertGreater(d.min(), 60.0)
            self.assertLess(q[q[:, 0] < -110, 1].min(), -75.0)

    def test_wrong_hand_or_penetration_does_not_flatten_cotton(self):
        for points in ([[0, 0, 2.0]], [[0.0, 1.0, 999]], [[1, 2, np.nan]], [[9, 7]]):
            with self.subTest(points=points), self.assertRaises(ValueError):
                cloth.press(self.q, np.array(points), 0.0)


if __name__ == "__main__":
    unittest.main()
