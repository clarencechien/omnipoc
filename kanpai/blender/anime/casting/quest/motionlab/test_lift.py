"""Sleeve fitting, the closed wrist chain and measurable 28d silhouettes."""

from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import unittest

import numpy as np

import lift_profile as profile
import lift_motion as motion
import lift_sleeve as cloth
from joints import T, length, mul

M = Path(__file__).resolve().parent
WORK = os.getenv("KANPAI_TAKE")


class Pattern(unittest.TestCase):
    def test_weight_is_borrowed_locally(self):
        for actor, settings in motion.STYLE.items():
            sign = settings[0]
            side = motion.side(sign)
            clav = "Clavicle" + side
            blade = "Scapula" + side
            groups = {
                "Chest": np.array([0.6, 0.8, 0.7]),
                clav: np.array([0.35, 0.2, 0.3]),
                "Lumbar": np.array([0.05, 0, 0]),
            }
            q = np.array([[0, 0.02, -0.04], [-sign, 0.02, -0.04], [0, 0, -1.0]])
            out = cloth.yoke(actor, q, groups)
            self.assertGreater(out[blade][0], 0.06)
            np.testing.assert_array_equal(out[blade][1:], [0, 0])
            np.testing.assert_allclose(sum(out.values()), 1, rtol=0, atol=1e-14)
            np.testing.assert_array_equal(out["Lumbar"], groups["Lumbar"])
            self.assertNotIn(blade, groups)

    def test_no_pop_at_join_or_cuff(self):
        for name, settings in motion.STYLE.items():
            tag = motion.side(settings[0])
            shape = (55, 32)
            rng = np.random.default_rng(4)
            data = rng.dirichlet([1, 1, 2, 3, 2], size=np.prod(shape)).T
            keys = ["Chest"] + [s + tag for s in ["Scapula", "Arm", "Forearm", "Twist"]]
            weights = dict(zip(keys, data))
            fitted = cloth.sleeve_weights(name, shape, weights)
            self.assertGreaterEqual(np.min(list(fitted.values())), 0.0)
            np.testing.assert_allclose(sum(fitted.values()), 1, rtol=0, atol=1e-14)
            for k in keys:
                now = fitted[k].reshape(shape)
                old = weights[k].reshape(shape)
                np.testing.assert_array_equal(now[0], old[0])
                np.testing.assert_array_equal(now[22:], old[22:])
            self.assertGreater(fitted["Arm" + tag].reshape(shape)[16].mean(), 0.9)

    def test_ordered_armpit_depth(self):
        self.assertEqual(profile.rolloff([-np.inf, 6, 12, 11, 14, 12, 10, 20]), 4.0)
        self.assertEqual(profile.rolloff([-np.inf, 3, 5, 6]), 0.0)
        for values in ([], [-np.inf], [1, -np.inf, 2], [3, 2, np.nan], [np.nan, 2, 3], [np.inf, 4]):
            with self.assertRaises(ValueError):
                profile.rolloff(values)

    def test_oblique_straight_sleeve(self):
        # Move the same parallel sides through three elevations. A world
        # vertical height test would give three different answers.
        x, y = np.meshgrid(np.linspace(-0.5, 1.0, 21), [-0.13, 0.13], indexing="ij")
        grid = np.stack([x, y], axis=2)
        axes = np.eye(3)[:, :2]
        edges = profile.cap.edges(*x.shape)
        for tilt in (-0.6, 0, 0.6):
            rot = np.array([[np.cos(tilt), np.sin(tilt)], [-np.sin(tilt), np.cos(tilt)]])
            arm = grid @ rot @ axes.T
            tip = axes @ rot[0]
            self.assertEqual(
                profile.inspect(np.zeros(3), tip, axes, arm, arm, edges, edges), [0.0, 0.0]
            )


@unittest.skipUnless(WORK, "Set KANPAI_TAKE to the performance work folder")
class Arm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = {n: motion.recorded(WORK, n) for n in motion.STYLE}
        cls.new = {n: motion.rigged(motion.transfer(deepcopy(t))) for n, t in cls.old.items()}

    def test_contact_and_performance_unchanged(self):
        for name, before in self.old.items():
            with self.subTest(name=name):
                t = self.new[name]
                (tag,) = t.props
                changed = {k + tag for k in ["Clavicle", "Arm", "Forearm", "Twist"]}
                for k, v in before.D.items():
                    if k in changed:
                        self.assertGreater(np.max(abs(t.D[k] - v)), 1e-3)
                    else:
                        np.testing.assert_array_equal(t.D[k], v)
                for k, v in before.controls.items():
                    np.testing.assert_array_equal(t.controls[k], v)
                np.testing.assert_array_equal(before.props[tag], t.props[tag])
                np.testing.assert_array_equal(before.world, t.world)
                t.audit()
                self.assertEqual(len(t.D), 52)
                self.assertLess(t.diagnostics["join_error_mm"], 0.001)
                with self.assertRaises(ValueError):
                    motion.transfer(t)
                with self.assertRaises(ValueError):
                    motion.rigged(t)

    def test_turns_with_chest_and_settles(self):
        for name, t in self.new.items():
            old = self.old[name]
            (tag,) = t.props
            shoulder = t.at("Arm" + tag)
            peak = t.lift_control.elevation.argmax()
            delta = mul(T(t.R["Chest"]), shoulder - old.at("Arm" + tag)) * 1000
            self.assertGreater(delta[peak, 2], 6)
            self.assertLess(delta[peak, 1], -0.8)
            self.assertLess(length(delta).max(), 19)
            np.testing.assert_allclose(shoulder, t.at("Scapula" + tag), atol=1e-9, rtol=0)
            self.assertLess(length(np.diff(delta, axis=0)).max(), 3)
            self.assertLess(np.linalg.norm(delta[0]), 1.0)
            self.assertGreater(np.ptp(np.degrees(t.lift_control.roll)), 10)

    def test_gusset_is_unchanged_at_both_ends(self):
        n, m = 41, 28
        rows = np.linspace(0, 1, n)
        cols = np.arange(m) / m
        for t in self.new.values():
            (tag,) = t.props
            a = t.at("Arm" + tag)
            b = t.at("Forearm" + tag)
            q = a[:, None, :] + (b - a)[:, None, :] * rows[None, :, None] * 2
            uv = np.column_stack([np.cos(2 * np.pi * cols), np.zeros(m), np.sin(2 * np.pi * cols)])
            shape = q[:, :, None, :] + 0.062 * uv
            for fold in (False, True):
                out = cloth.relief(t, shape, rows, cols, folds=fold)
                self.assertTrue(np.isfinite(out).all())
                self.assertGreater(length(out).max(), 0.0004)
                self.assertLess(length(out).max(), 0.017)
                np.testing.assert_array_equal(out[:, [0, -1]], 0.0)
                np.testing.assert_array_equal(out[:, rows > 0.6], 0.0)
                np.testing.assert_array_equal(out[t.lift_control.elevation <= 28], 0.0)


class Review(unittest.TestCase):
    @staticmethod
    def digest(name):
        return hashlib.sha256((M / name).read_bytes()).hexdigest()

    def test_profile_tracks_previous_delivery(self):
        reference = json.loads((M / "cheers-shoulder.json").read_bytes())
        profiles = [
            json.loads((M / (s + "-profile.json")).read_bytes()) for s in ("exchange", "lift")
        ]
        for key, data in zip(("cheers-exchange-clearance.json", "lift-clearance.json"), profiles):
            self.assertEqual(self.digest(key), data["clearance_sha256"])
            for k, d in data["scripts"].items():
                self.assertEqual(self.digest(k), d)
            self.assertEqual(set(data["cast"]), set(motion.STYLE))
        for name, prior in reference["cast"].items():
            original, new = [d["cast"][name] for d in profiles]
            self.assertEqual((original["bones"], new["bones"]), (51, 52))
            self.assertEqual(original["peak"], new["original_peak"])
            self.assertEqual(new["arm"], prior["arm"])
            f = str(new["original_peak"])
            for u, table in prior["projected_dip_mm"].items():
                old_top = original["peaks_mm"][f][u][0]
                self.assertAlmostEqual(old_top, table["finish"], delta=0.03)
                self.assertLess(new["peaks_mm"][f][u][0], old_top)
            self.assertLess(new["peaks_mm"][f]["29"][1], original["peaks_mm"][f]["29"][1])
            self.assertEqual(new["frames"], 146)
            self.assertGreater(new["raised_frames"], 85)
            self.assertLess(new["max_clavicle_arm_gap_mm"], 0.001)
            self.assertIn(str(new["peak"]), new["peaks_mm"])

    def test_wrist_countercheck_matches_room_pass(self):
        import cheers_exchange_edit as editor
        from cheers_table_edit import check_samples

        doc = json.loads((M / "lift-clearance.json").read_bytes())
        check_samples(doc)
        editor.evidence(doc)
        for src in ("lift_motion.py", "lift_sleeve.py", "lift_stage.py"):
            self.assertEqual(doc["scripts"][src], self.digest(src))
        hand = json.loads((M / "lift-hands.json").read_bytes())
        self.assertEqual(set(hand["hands"]), set(motion.STYLE))
        for file, sha in hand["scripts"].items():
            self.assertEqual(self.digest(file), sha)
        for name, item in hand["hands"].items():
            self.assertGreater(item["shifted_delta_mm"], 0.09)
            self.assertLess(item["max_delta_mm"], 0.01)
            self.assertEqual(item["source"], doc["hands"][name]["source"])
            self.assertEqual(item["frames"], 146)
        self.assertEqual(len(doc["samples"]), 438)

    def test_suit_layers_are_tied_to_this_take(self):
        from lift_edit import require_yoke

        room = json.loads((M / "lift-clearance.json").read_bytes())
        suits = json.loads((M / "lift-yoke.json").read_bytes())
        require_yoke(suits, room)
        for name, report in suits["suits"].items():
            self.assertEqual(report["intersections"], 0)
            self.assertEqual(sum(report["samples"].values()), 3 * 146 * 3)
            for field, bad in (("frames", 145), ("motion", "wrong"), ("intersections", 1)):
                mistake = deepcopy(suits)
                mistake["suits"][name][field] = bad
                with self.assertRaises(ValueError):
                    require_yoke(mistake, room)
        wrong = deepcopy(suits)
        ray = wrong["suits"]["Senior"]["spot"]["depth_mm"]
        ray["shirt"] = ray["jacket"] - 1
        with self.assertRaises(ValueError):
            require_yoke(wrong, room)

    def test_all_raised_poses_contribute_to_the_profile(self):
        old, new = [
            json.loads((M / f"{k}-profile.json").read_bytes())["cast"] for k in ("exchange", "lift")
        ]
        for name in motion.STYLE:
            for region in ("notch", "underarm"):
                for stat in ("p95_mm", "max_mm"):
                    with self.subTest(actor=name, region=region, stat=stat):
                        self.assertLess(new[name][region][stat], old[name][region][stat])


class Delivery(unittest.TestCase):
    def setUp(self):
        self.read = lambda name: json.loads((M / (name + ".json")).read_bytes())
        self.clean = self.read("kanpai-lift-28d")
        self.title = self.read("kanpai-lift-28d-lyrics")
        self.previous = self.read("kanpai-cheers-exchange")

    def test_preserve_the_two_walks_and_song(self):
        old = self.read("kanpai-stride-mv")
        new = self.read("kanpai-lift-mv")
        self.assertEqual(set(old["replaced"]), {"23", "30a"})
        self.assertEqual(new["replaced"], {"28d": [4271, 4417]})
        self.assertEqual(new["source_sha256"], old["sha256"])
        self.assertEqual(new["insert_sha256"], self.title["sha256"])
        self.assertEqual(new["unmodified_frames"], 4794)
        self.assertEqual((new["frames"], new["fps"], new["chapters"]), (4940, 25, 36))
        for key in ("soundtrack", "languages", "cues", "mode", "lyric_frames", "lyrics_sha256"):
            self.assertEqual(new[key], old[key])
        self.assertEqual(new["languages"], ["ja", "zh-Hant"])
        self.assertEqual(new["mode"], "burned-in")

    def test_every_pose_is_a_new_cpu_frame(self):
        for k in ("cuts", "shutter", "samples", "fps", "source_frames", "soundtrack"):
            self.assertEqual(self.clean[k], self.previous[k])
            self.assertEqual(self.clean[k], self.title[k])
        self.assertEqual(self.clean["dimensions"], [1280, 720])
        self.assertEqual((self.clean["renderer"], self.clean["device"]), ("CYCLES", "CPU"))
        self.assertEqual((self.clean["frames"], self.clean["samples"]), (146, 44))
        hashes = self.clean["native_frames"]
        self.assertEqual(len(hashes), 146)
        self.assertEqual(len(set(hashes)), 146)
        self.assertTrue(set(hashes).isdisjoint(self.previous["native_frames"]))
        for view in (self.clean, self.title):
            self.assertEqual(view["clearance_sha256"], Review.digest("lift-clearance.json"))
        self.assertFalse(self.clean["lyrics"])
        self.assertEqual(self.title["lyrics"], ["ja", "zh-Hant"])
        self.assertEqual(self.title["pixel_checks"]["all_frames"], 146)

    def test_six_review_windows_match_the_two_shots(self):
        from lift_focus import CUTS, COUNT, RATE

        focus = self.read("kanpai-lift-focus")
        pair = self.read("kanpai-lift-pair")
        self.assertEqual(focus["before"], pair["top"])
        self.assertEqual(focus["after"], pair["bottom"])
        self.assertEqual(focus["before"], self.previous["sha256"])
        self.assertEqual(focus["after"], self.clean["sha256"])
        for review in (focus, pair):
            self.assertFalse(review["audio"])
            self.assertGreater(min(review["min_luma_psnr_db"]), 38)
        self.assertEqual((COUNT, focus["fps"]), (152, str(RATE)))
        self.assertEqual(focus["frames"], COUNT)
        self.assertEqual(pair["frames"], 146)
        self.assertEqual((focus["duration"], pair["duration"]), (18.24, 11.68))
        ranges = {
            name: (start, end)
            for _, start, end, cast in self.clean["cuts"]
            if len(cast) == 2
            for name in cast
        }
        self.assertEqual(set(ranges), set(motion.STYLE))
        self.assertCountEqual((r[0] for r in CUTS), ranges.keys())
        for u, (name, _, _, a, b, x, y) in zip(focus["windows"], CUTS, strict=True):
            self.assertEqual(u, dict(who=name, first=a, last=b, x=x, y=y))
            self.assertEqual((a, b), ranges[name])
            self.assertTrue(0 <= x <= 640 and 0 <= y <= 120 and x % 2 == y % 2 == 0)


if __name__ == "__main__":
    unittest.main()
