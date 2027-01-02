"""Frame clocks, fall envelopes and paired measurements at the whiteboard."""

from pathlib import Path
from types import SimpleNamespace
import json, unittest
import numpy as np

import sweep_notices as notes
import sweep_notice_check as audit


class TestPaper(unittest.TestCase):
    def test_order_does_not_change_any_cues(self):
        random = np.random.default_rng(19)
        cues = random.uniform(0.03, 0.72, (15, 6))
        times = notes.releases(cues).reshape(15, 6)
        self.assertTrue(np.all(times[:, 1:] < times[:, :-1]))
        np.testing.assert_array_equal(np.sort(cues, axis=1), times[:, ::-1])
        with self.assertRaises(ValueError):
            notes.releases(np.zeros(89))
        cues[2, 4] = np.nan
        with self.assertRaises(ValueError):
            notes.releases(cues)

    def test_face_of_each_sheet_stays_between_the_hand_and_the_enamel(self):
        rng = np.random.default_rng(47)
        start = rng.uniform(0.994, 1.914, 2000)
        limits = rng.uniform(notes.HOLD, notes.FACE - notes.TOP - notes.CURL, len(start))
        t = rng.uniform(0.0, 1.1, len(start))
        twirl = rng.uniform(4.1, 8.2, len(t))
        y, a = notes.flap(t, twirl, 0.0, limits, start)
        self.assertTrue(np.all(a <= 0))
        self.assertTrue(np.all(y <= notes.FACE - notes.TOP))
        self.assertTrue(np.all(y + notes.FALL * np.sin(a) - notes.CURL + 1e-10 >= limits))
        y, a = notes.flap(0.0, twirl, 0.31, limits, start)
        np.testing.assert_allclose(y, notes.FACE - notes.TOP)
        np.testing.assert_allclose(a, 0.0)
        with self.assertRaises(ValueError):
            notes.flap(0.0, twirl, 0.0, notes.FACE, start)

    def test_free_drop_clears_the_lip_before_the_pen(self):
        z0 = np.linspace(0.994, 1.914, 6)
        first = 0.11 + np.sqrt((z0 - 0.927) / 2.84)
        x, z, _ = notes.track(first, (0.0, z0), 0.12, 0.016, 5.8)
        np.testing.assert_allclose(z, 0.927)
        self.assertTrue(np.all(abs(x) <= 0.0025))
        y, _ = notes.flap(first, 6.0, -0.3, notes.HOLD, z0)
        self.assertTrue(np.all(y + 0.0005 < 1.6315))

    def test_left_and_right_edges_of_temporal_window(self):
        n = notes.N
        xz = np.zeros((n, 1, 2))
        radius = np.full((n, 1), 0.011)
        depth = np.full((n, 1), 1.1)
        depth[0, 0] = 1.641
        depth[-1, 0] = 1.693
        for t, d in [
            (1, 1.641),
            (3, 1.641),
            (4, notes.HOLD),
            (n - 3, notes.HOLD),
            (n - 2, 1.693),
            (n, 1.693),
        ]:
            a = notes.clearance((xz, radius, depth), t, [(0.0, 0.0), (0.41, 0.0)])
            np.testing.assert_allclose(a, [d, notes.HOLD])
        for t in (0, n + 1):
            with self.assertRaises(ValueError):
                notes.clearance((xz, radius, depth), t, [(0.0, 0.0)])
        with self.assertRaisesRegex(ValueError, "ten arms"):
            notes.limits({})

    def test_complete_tray_corners_only(self):
        points = [
            [x, y, z] for x in (-1.8975, 1.8975) for y in (-0.1385, 0.0045) for z in (-0.692, -0.67)
        ]

        class V:
            def __init__(self, coords):
                self.x, self.y, self.z = coords

            def __iter__(self):
                return iter((self.x, self.y, self.z))

        vertices = [SimpleNamespace(co=V(a)) for a in points + [[1.8975, -0.1385, -0.392]]]
        data = SimpleNamespace(vertices=vertices, update=lambda: None)
        panel = SimpleNamespace(
            children=[SimpleNamespace(name="Whiteboard | Satin anodized edge", data=data)]
        )
        notes.ledge(panel)
        self.assertEqual([abs(v.co.x) for v in vertices], [notes.TRAY_HALF] * 8 + [1.8975])
        with self.assertRaises(ValueError):
            notes.ledge(panel)

    def test_old_shots_and_partial_shots_fail(self):
        stamp = {"notices": notes.profile()}
        notes.require("10", [])
        notes.require("20", [stamp, stamp])
        for logs in ([], [{}], [stamp, {}]):
            with self.assertRaisesRegex(ValueError, "hand clearance"):
                notes.require("20", logs)

    def test_longer_lens_gets_out_of_the_way_before_contact(self):
        base = ((0.036, -3.634, 1.563), (0.033, 1.434, 1.433), 38.57, 8.45, (0.0, 1.231, 1.391))
        track = [notes.lens(base, i) for i in range(1, notes.N + 1)]
        self.assertEqual(track[0], track[notes.HOLD_THROUGH - 1])
        self.assertGreater(track[0][2], base[2])
        self.assertLess(track[0][0][2], base[0][2])
        self.assertTrue(np.all(np.diff([t[2] for t in track]) <= 0))
        for eye, aim, focal, iris, focus in track:
            self.assertEqual((aim, iris, focus), (base[1], base[3], base[4]))
            self.assertAlmostEqual((aim[1] - eye[1]) / focal, (aim[1] - base[0][1]) / base[2])
        for t in track[81:]:
            self.assertIs(t, base)
        with self.assertRaises(ValueError):
            notes.lens(base, 0)


class TestPass(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("kanpai-sweep-notices.json").read_text())

    def test_board_and_both_hands_for_every_actor(self):
        stats = audit.check(self.data)
        self.assertEqual(stats["pairs"], 81 * 253 * 124)
        self.assertGreater(stats["nearest_plane_mm"], 0)
        self.assertIn(
            "白板", audit.require({"settings": [{"notices": notes.profile()}]}, self.data)
        )
        with self.assertRaises(ValueError):
            audit.require({"settings": [{}]}, self.data)
        del self.data["cast"]["Pony"][".L"]
        with self.assertRaises(ValueError):
            audit.check(self.data)

    def test_disappearing_cuff_fails(self):
        self.data["cast"]["Lead"][".L"]["objects"] -= 1
        with self.assertRaises(ValueError):
            audit.check(self.data)

    def test_roll_through_the_panel_fails(self):
        self.data["note_back_to_board_mm"]["after"][40] = -0.001
        with self.assertRaises(ValueError):
            audit.check(self.data)

    def test_one_slip_through_a_sleeve_fails(self):
        self.data["cast"]["Junior"][".R"]["after"] = [[49, "cuff", 5, 14]]
        with self.assertRaises(ValueError):
            audit.check(self.data)

    def test_missing_surface_measurement_fails(self):
        self.data["cast"]["Bob"][".R"]["foremost_mm"].pop()
        with self.assertRaises(ValueError):
            audit.check(self.data)

    def test_new_or_unchecked_tray_hit_fails(self):
        row = self.data["fall_contacts"]["after"]
        for pair in ([1, 0], [0, 1], [-1, 0], [0, None], []):
            row[41] = pair
            with self.assertRaises(ValueError):
                audit.check(self.data)
        row.pop(41)
        with self.assertRaises(ValueError):
            audit.check(self.data)
