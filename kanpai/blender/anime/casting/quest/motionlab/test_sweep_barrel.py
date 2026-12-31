"""Regression checks for the clink cuffs and overlapping insert edits."""

from pathlib import Path
from types import SimpleNamespace
import json
import tempfile
import unittest

import numpy as np

import sweep_stage
import sweep_barrel as cut
from sweep_barrel_check import summarize
from sweep_edit import ordered_pickups


class Tailoring(unittest.TestCase):
    def test_ribbed_cotton_has_its_own_left_hand_fitting(self):
        root = Path(cut.__file__).parent
        data = json.loads((root / "kanpai-sweep-cotton.json").read_text())
        self.assertEqual(cut.side("24", "Lead"), ".L")
        self.assertEqual(cut.side("13", "Lead"), ".R")
        band, trim = cut.rib_draft(data)
        self.assertEqual(band.shape, (16, 68))
        self.assertEqual(trim.shape, (68,))
        self.assertTrue((trim >= 0).all() and (trim <= 12).all())
        with self.assertRaises(ValueError):
            cut.rib_draft(dict(data, side=".R"))
        with self.assertRaises(ValueError):
            cut.rib_draft(dict(data, coat_to_arm_mm=[0] * 16))
        actor = SimpleNamespace(who="Lead", shot="24", axes=np.full(3, 0.001))
        theta = np.arange(68) * np.pi / 34
        ring = 55 * np.column_stack((np.cos(theta), np.sin(theta), np.zeros_like(theta)))
        for label, n in (("Set sleeve", 81), ("Barrel cuff", 16)):
            raw = np.tile(ring, (n, 1, 1))
            raw[:, :, 2] = np.linspace(10.0, 440.0, n)[:, None]
            fitted = raw.copy()
            cut.tailor_panel(actor, label + ".R", fitted)
            np.testing.assert_array_equal(raw, fitted)
            cut.tailor_panel(actor, label + ".L", fitted)
            np.testing.assert_array_equal(raw[:, :, 2], fitted[:, :, 2])
            self.assertGreater(np.linalg.norm(raw[-1] - fitted[-1]), 1)
        cut.confirm({"Lead": actor}, "24")
        report = json.loads((root / "kanpai-sweep-mirror.json").read_text())
        take = dict(
            barrel_ticks=list(range(1, 117)), settings=[dict(clink_barrel=cut.version("24"))]
        )
        self.assertIn("93", cut.require_mirror(take, report))
        take["settings"][0]["clink_barrel"] = cut.REVISION
        with self.assertRaises(ValueError):
            cut.require_mirror(take, report)

    def test_glass_to_mouth_follows_only_the_drinking_arm(self):
        self.assertTrue(cut.active("13", "Lead"))
        for who in ("Junior", "Senior", "Bob", "Pony"):
            self.assertFalse(cut.active("13", who))
        self.assertFalse(cut.active("28c", "Lead"))
        with self.assertRaises(ValueError):
            cut.confirm({"Lead": SimpleNamespace()}, "13")
        lead = SimpleNamespace(clink_barrel=cut.REVISION, jacket_offset=True)
        cut.confirm({"Lead": lead}, "13")

    def test_two_pointing_gestures_keep_the_watch_on_the_other_wrist(self):
        from score import LENGTH

        report = json.loads(Path(cut.__file__).with_name("kanpai-sweep-point.json").read_text())
        takes = {}
        for shot in ("12", "28b"):
            self.assertTrue(cut.active(shot, "Lead"))
            for who in ("Junior", "Senior"):
                self.assertFalse(cut.active(shot, who))
            takes[shot] = dict(
                barrel_ticks=list(range(1, LENGTH[shot] + 1)),
                settings=[dict(clink_barrel=cut.REVISION)],
            )
        self.assertIn("233", cut.require_watch(takes, report))
        with self.assertRaises(ValueError):
            cut.require_watch(takes, {"12": report["28b"], "28b": report["12"]})
        with self.assertRaises(ValueError):
            cut.require_watch(takes, {"12": report["12"]})
        takes["28b"]["barrel_ticks"].remove(69)
        with self.assertRaises(ValueError):
            cut.require_watch(takes, report)

    def test_drink_rejects_early_cut_or_wrong_jacket(self):
        from copy import deepcopy
        from score import LENGTH

        report = json.loads(Path(cut.__file__).with_name("kanpai-sweep-sip.json").read_text())
        ticks = list(range(1, LENGTH["13"] + 1))
        take = dict(barrel_ticks=ticks, settings=[dict(clink_barrel=cut.REVISION)])
        self.assertIn("第 86 格", cut.require_sip(take, report))
        for invalid in (ticks[1:], ticks[:85] + ticks[86:], ticks[:-1], ticks + [1]):
            with self.assertRaises(ValueError):
                cut.require_sip(dict(take, barrel_ticks=invalid), report)
        with self.assertRaises(ValueError):
            cut.require_sip(dict(take, settings=take["settings"] + [{}]), report)
        for key, bad in (
            ("checked", 246),
            ("upper_contact_ticks", [83]),
            ("jacket_to_shirt_mm", [2, 4, float("nan")]),
            ("edge_mm", report["stock"]["edge_mm"]),
        ):
            invalid = deepcopy(report)
            invalid["both"][key] = bad
            with self.assertRaises(ValueError):
                cut.require_sip(take, invalid)
        invalid = deepcopy(report)
        invalid["both"]["at_mouth"]["ticks"] = [87, 87]
        with self.assertRaises(ValueError):
            cut.require_sip(take, invalid)

    def test_front_deltoid_yields_locally_without_a_foldover(self):
        from sweep_sleeve import loaded_shoulder

        origin = np.array([-0.2178, -0.0034, 1.1433])
        test = np.array(
            [
                [0.015, -0.037, -0.022],
                [0.015, -0.037, -0.052],
                [0.010, -0.031, -0.077],
                [0.0, 0.0, -0.201],
            ]
        )
        offset = loaded_shoulder(origin + test, origin)
        np.testing.assert_allclose(offset[0], [-0.003, 0.008, -0.0055], atol=1e-7)
        np.testing.assert_allclose(offset[1:], 0.0, atol=1e-10)
        xyz = (
            np.stack(
                np.meshgrid(
                    np.linspace(-0.024, 0.054, 19),
                    np.linspace(-0.071, -0.005, 19),
                    np.linspace(-0.054, 0.018, 37),
                ),
                axis=-1,
            ).reshape(-1, 3)
            + origin
        )
        eps = 1.0e-6
        grad = np.stack(
            [
                (loaded_shoulder(xyz + v, origin) - loaded_shoulder(xyz - v, origin)) / (2 * eps)
                for v in eps * np.eye(3)
            ],
            axis=-1,
        )
        for gain in (0.0, 0.5, 1):
            self.assertGreater(np.min(np.linalg.det(np.eye(3) + gain * grad)), 0.42)

    def test_second_fold_is_separate_from_the_armhole_and_elbow(self):
        from sweep_sleeve import loaded_shoulder, sleeve_return

        pivot = np.array([-0.21777, -0.0034, 1.14328])
        test = pivot + np.array(
            [[0.001, 0.039, -0.104], [0.001, 0.039, -0.173], [0.001, 0.039, -0.057]]
        )
        np.testing.assert_allclose(sleeve_return(test, pivot)[0], [0, -0.004, 0], atol=1.0e-7)
        np.testing.assert_allclose(sleeve_return(test, pivot)[1:], 0.0, atol=1.0e-9)
        np.testing.assert_allclose(loaded_shoulder(test, pivot), 0.0, atol=1.0e-9)
        line = test[0] + np.linspace(-0.096, 0.096, 200)[:, None] * np.array([0.0, 1.0, 0.0])
        self.assertTrue(np.all(np.diff((line + sleeve_return(line, pivot))[:, 1]) > 0))

    def test_second_lining_only_on_the_raising_arm_and_reset_after_baseline(self):
        import sweep_sleeve as sleeve
        from sweep_collar import before_cuffs

        for shot in ("11", "28a"):
            self.assertEqual(sleeve.clink_lining(shot, "Junior", ".L"), 0.0073)
            self.assertIsNone(sleeve.clink_lining(shot, "Junior", ".R"))
            self.assertIsNone(sleeve.clink_lining(shot, "Senior", ".L"))
            with before_cuffs():
                self.assertIsNone(sleeve.clink_lining(shot, "Junior", ".L"))
                self.assertFalse(cut.active(shot, "Senior"))
            self.assertTrue(cut.active(shot, "Senior"))
            self.assertEqual(sleeve.clink_lining(shot, "Junior", ".L"), 0.0073)
        self.assertIsNone(sleeve.clink_lining("09", "Junior", ".L"))

    def test_four_stitches_per_station_across_the_wrap(self):
        d = np.ones((2, 68)) * 19
        d[0, -1] = 2.45
        d[1, 2] = 4
        d[1, 11] = 5
        reduced = cut.sectors(d)
        self.assertEqual(len(reduced), 17)
        self.assertEqual((reduced[0], reduced[1], reduced[3]), (2.45, 4, 5))
        for invalid in [d[:, 1:], -d, d * np.nan, d[:0]]:
            with self.assertRaises(ValueError):
                cut.sectors(invalid)

    def test_cut_on_the_glass_side_and_keep_cloth_outside_the_opening(self):
        marks = json.loads(cut.RECORD.read_text())
        self.assertEqual(set(marks), set(cut.SIDES))
        for who, side in cut.SIDES.items():
            entry = marks[who]
            self.assertEqual(entry["side"], side)
            shirt, coat = cut.pattern(who)
            self.assertEqual(shirt.shape, (16, 68))
            self.assertTrue(np.all((shirt >= 0) & (shirt <= 9.3 + 1e-8)))
            self.assertEqual(coat.shape, (68,))
            self.assertGreater(float(coat.max()), 6)
            self.assertLessEqual(float(coat.max()), 9.201)
            self.assertLess(float(np.max(np.abs(coat - np.roll(coat, 1)))), 2)
            for edited in (
                {"side": ".X"},
                {"coat_to_arm_mm": [0] * 16},
                {"coat_to_shirt_mm": [-0.01] * 17},
            ):
                with self.assertRaises(ValueError):
                    cut.draft(who, {**entry, **edited})
        for who in ("Bob", "Pony", "Host"):
            self.assertFalse(cut.active("28a", who))
        self.assertFalse(cut.active("28d", "Lead"))
        self.assertFalse(cut.active("17", "Lead"))

    def test_taper_and_buttons_share_the_same_distal_displacement(self):
        angles = np.linspace(-np.pi, np.pi, 68, endpoint=False)[None, :]
        z = np.arange(81)[:, None] * 4 + 270
        xyz = np.stack(
            np.broadcast_arrays(-135 - 27 * np.sin(angles), 21 + 35 * np.cos(angles), z), axis=-1
        )
        axes = np.array([0.00157, -0.00157, -0.00157])
        a = SimpleNamespace(who="Lead", shot="11", axes=axes)
        q = xyz.copy()
        cut.tailor_panel(a, "Set sleeve.L", q)
        np.testing.assert_array_equal(q, xyz)
        cut.tailor_panel(a, "Set sleeve.R", q)
        np.testing.assert_array_equal(q[:-19], xyz[:-19])
        np.testing.assert_array_equal(q[..., 2], xyz[..., 2])
        dist = np.linalg.norm((q - xyz) * axes, axis=-1) * 1000
        np.testing.assert_allclose(dist[-1], cut.pattern("Lead")[1], atol=1e-8)
        col = int(np.argmax(dist[-1]))
        button = xyz[-5, col]
        np.testing.assert_allclose(cut.move_button(a, "Kissing button", button), q[-5, col])
        np.testing.assert_array_equal(cut.move_button(a, "Other", button), button)
        np.testing.assert_array_equal(cut.move_button(a, "Kissing button", -button), -button)
        with self.assertRaises(ValueError):
            cut.close_coat(xyz[:60], axes, np.ones(68))
        with self.assertRaises(ValueError):
            cut.close_coat(xyz, axes, np.full(68, 58))

    def test_do_not_promote_a_hidden_seam_to_a_clear_wrist(self):
        row = dict(
            tick=29,
            nearest=[213.2, 222],
            d=np.ones((4, 68)) * 4.2,
            lip=[5.0] * 68,
            under=[9.0] * 68,
            touch={"inside/arm": 3},
        )
        take = dict(shot="28a", who="Junior", readings=[row])
        self.assertEqual(summarize(take, [29])["upper_contact_ticks"], [29])
        with self.assertRaises(ValueError):
            summarize(take, [28, 29])
        for change in (
            dict(nearest=[83, 211]),
            dict(touch={"edge/hem": 1}),
            dict(lip=[0.0] * 68),
            dict(under=[]),
            dict(d=np.zeros((3, 68))),
        ):
            with self.assertRaises(ValueError):
                summarize({**take, "readings": [{**row, **change}]}, [29])

    def test_ignore_a_shirt_only_win_if_the_jacket_is_wider(self):
        from sweep_barrel_check import progression

        def take(wrist, lip, frame=29):
            row = dict(
                tick=frame,
                d=np.full((4, 68), wrist),
                lip=[lip] * 68,
                under=[22] * 68,
                nearest=[],
                touch={},
            )
            return dict(who="Lead", shot="11", readings=[row])

        stock, first, final = take(16, 14), take(9, 18), take(9, 10)
        tests = progression(stock, first, final)["fittings"]
        self.assertEqual(tests["both"]["jacket_to_shirt_mm"], [10] * 3)
        for broken in (first, take(9, 16), take(9, 12, 28), dict(final, who="Senior")):
            with self.assertRaises(ValueError):
                progression(stock, first, broken)

    def test_read_both_wrist_trials_and_reject_stale_or_missing_sections(self):
        import copy

        report = json.loads(Path(cut.__file__).with_name("kanpai-sweep-barrel.json").read_text())
        self.assertEqual(cut.require_trials(report), 504)
        for error in (
            {"checked": 50},
            {"arm": ".R"},
            {"upper_contact_ticks": [19]},
            {"closest_upper_contact_mm": 233.0},
            {"jacket_to_shirt_mm": [1, 4, 0]},
            {"shirt_mm": [1, 2, float("nan")]},
        ):
            copy_of = copy.deepcopy(report)
            copy_of["shots"]["11"]["Junior"].update(error)
            with self.assertRaises(ValueError):
                cut.require_trials(copy_of)
        report["comparison"]["fittings"]["both"]["shirt_mm"] = [1, 8, 23]
        with self.assertRaises(ValueError):
            cut.require_trials(report)

    def test_all_three_cuffs_must_be_fitted_to_enter_the_camera(self):
        actors = {
            who: SimpleNamespace(clink_barrel=cut.REVISION, jacket_offset=1) for who in cut.SIDES
        }
        cut.confirm(actors, "28a")
        del actors["Junior"].jacket_offset
        with self.assertRaises(ValueError):
            cut.confirm(actors, "28a")

    def test_conform_requires_each_new_frame_and_an_identifiable_revision(self):
        takes = {
            s: dict(
                barrel_ticks=list(cut.needed(s)), settings=[{}, dict(clink_barrel=cut.REVISION)]
            )
            for s in ("11", "28a")
        }
        self.assertIn("28a", cut.require(takes))
        for shot in takes:
            t = takes[shot]
            with self.assertRaises(ValueError):
                cut.require({**takes, shot: {**t, "barrel_ticks": t["barrel_ticks"][1:]}})
            with self.assertRaises(ValueError):
                cut.require({**takes, shot: {**t, "settings": [{}]}})


class Inserts(unittest.TestCase):
    def test_check_each_level_and_allow_an_insert_to_span_two_batches(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)

            def add(a, b, layer):
                parent = layer / "pickups"
                parent.mkdir(exist_ok=True, parents=True)
                path = parent / f"11-{a:03}-{b:03}.mp4"
                path.touch()
                path.with_suffix(".json").write_text(json.dumps(dict(lo=a, hi=b, engine="CYCLES")))

            add(1, 29, root)
            add(30, 58, root)
            add(23, 32, root / "inserts")
            sequence = list(ordered_pickups(root, "11", 116))
            self.assertEqual([p[2] for p in sequence], [False, False, True])
            with self.assertRaisesRegex(ValueError, "sequence"):
                list(ordered_pickups(root, "11", 57))
            add(60, 65, root / "inserts")
            with self.assertRaisesRegex(ValueError, "checked pickup"):
                list(ordered_pickups(root, "11", 116))
            add(45, 64, root)
            with self.assertRaisesRegex(ValueError, "sequence"):
                list(ordered_pickups(root, "11", 116))
