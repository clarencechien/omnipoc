"""Both sides of a suit must follow the actual performer and shot."""

import json
import unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import sweep_pair_cuffs as pair
import sweep_barrel as jacket
import sweep_birthday as meal
import sweep_waiting as waiting
import sweep_gesture as gesture
import sweep_watchseat as strap
from score import LENGTH


class WaitingHands(unittest.TestCase):
    def test_independent_phrases_return_before_either_strike(self):
        shapes = []
        for (name, tag), params in waiting.REST.items():
            ticks = np.arange(1, LENGTH["26"] + 1)
            weight, step, roll, curl = waiting.action(name, tag, ticks)
            end = waiting.RETURN[name] - 1
            self.assertEqual(weight[0], 1)
            for signal in weight, step, roll, curl:
                self.assertTrue(np.isfinite(signal).all())
                np.testing.assert_array_equal(signal[end:], 0)
            self.assertGreater(np.ptp(step[:, 2]), 0.018)
            self.assertLess(np.max(np.linalg.norm(np.diff(step, axis=0), axis=1)), 0.004)
            self.assertLess(np.max(np.abs(np.diff(roll))), 3.9)
            shapes.append(tuple(np.round(roll, 3)))
        self.assertEqual(len(set(shapes)), 4)

    def test_resting_hand_holds_then_leaves_before_applause(self):
        ticks = np.arange(1, LENGTH["26"] + 1)
        for who, (tag, _, _, _, down, up, free) in waiting.LAND.items():
            self.assertEqual(tag, {"Junior": ".R", "Senior": ".L"}[who])
            self.assertLess(down, waiting.REFERENCE)
            self.assertLess(waiting.REFERENCE, up)
            self.assertLess(up, free)
            self.assertLess(free, waiting.RETURN[who])
            weights = waiting.envelope(who, ticks)
            self.assertTrue((np.diff(weights[:down]) > 0).all())
            np.testing.assert_array_equal(weights[down - 1 : up], 1)
            self.assertTrue((np.diff(weights[up - 1 : free]) < 0).all())
            np.testing.assert_array_equal(weights[free - 1 :], 0)

    def test_support_plate_keeps_earlier_motion_on_the_left(self):
        from unittest.mock import patch
        import sweep_proof as proof

        def movie(label):
            return (Path("source.mp4"), [], [dict(config=dict(waiting=label))])

        source = Path("plates")
        revised = movie(waiting.REVISION)
        suspended = movie("cake anticipation v2")
        for sides in ([revised], [suspended, suspended]):
            with patch.object(proof, "interleave", side_effect=sides), self.assertRaises(
                ValueError
            ):
                proof.support_sheet(source, source, 3)
        with patch.object(proof, "interleave", side_effect=[suspended, revised]), patch.object(
            proof, "tiled"
        ), patch.object(proof, "digest", return_value="verified"), patch.object(
            proof, "card", side_effect=lambda *a, **k: dict(tick=a[3][1])
        ):
            rows = proof.support_sheet(source, source, 3)["stills"]
        self.assertEqual([item["tick"] for item in rows], [21, 27, 47, 83])

    def test_forearm_support_changes_sides_without_stacking(self):
        import sweep_sleeve as tailoring

        for shot in ("26", "10"):
            t = SimpleNamespace(who="Senior", shot=shot, F=LENGTH[shot])
            loose, seated = tailoring.contact_load(t)
            np.testing.assert_allclose(loose + seated, tailoring.rest_pressure(t))
            self.assertGreaterEqual(np.min([loose, seated]), 0)
            if shot == "10":
                np.testing.assert_array_equal(seated, 0)
                continue
            self.assertEqual((loose[82], seated[82]), (0, 1))
            self.assertEqual((loose[178], seated[178]), (1, 0))
            np.testing.assert_array_equal((loose + seated)[192:], 0)
        # Inside of the elbow, outer radius and a point on the ulna.
        base = np.array(
            [
                [0.0, 0.0, 0.0],
                [0.0, 0.0, -0.22],
                [0.04, -0.04, -0.065],
                [-0.03, 0.04, -0.065],
                [0.0, 0.0, -0.065],
            ]
        )
        inside = tailoring.forearm_pad(base, base[0], base[1])
        outside = tailoring.forearm_pad(base, base[0], base[1], depth=0.0068, palm_down=True)
        np.testing.assert_allclose(inside[[0, 1, 3, 4]], 0)
        np.testing.assert_allclose(outside[[0, 1, 2, 4]], 0)
        self.assertAlmostEqual(np.linalg.norm(outside[3]), 0.0068)
        self.assertLess(np.dot(outside[3], base[3]), 0)
        np.testing.assert_allclose(outside[:, 2], 0)

    def test_same_material_points_must_stay_on_wood(self):
        from sweep_table import PUB_TABLE

        pads = meal.Pads("Junior")
        pads.groups = np.arange(10).reshape(5, 2)
        vertices = np.zeros((10, 3))
        with self.assertRaises(ValueError):
            pads.read(2, None, None, vertices)
        for tick in range(1, pads.free + 1):
            resting = pads.down <= tick <= pads.up
            vertices[:, 2] = PUB_TABLE.top + 0.024
            if resting:
                vertices[2, 2] = PUB_TABLE.top + (0.005 if tick % 2 else 0.011)
                vertices[4:8, 2] = PUB_TABLE.top + 0.0008
                if tick == pads.up:
                    # A second sample under the finger stays in place while
                    # the original point slides. Checking only Z misses it.
                    vertices[4, 0] = 0.012
                    vertices[4, 2] += 0.0001
            pads.read(tick, None, None, vertices)
        report = pads.report()
        self.assertEqual(report["pad_drift_mm"], [12, 0])
        with self.assertRaises(ValueError):
            meal.require_rest("Junior", report)
        report["pad_drift_mm"] = [0, 0]
        meal.require_rest("Junior", report)
        for finger, span in ((1, [5, 5]), (2, [0.6, 4.7]), (3, [-1, 0.3])):
            other = deepcopy(report)
            other["finger_height_mm"][finger] = span
            with self.assertRaises(ValueError):
                meal.require_rest("Junior", other)

    def test_do_not_open_a_held_prayer_or_move_a_prop(self):
        for name, shot in [("Lead", "26"), ("Senior", "10"), ("Junior", "29a")]:
            a = SimpleNamespace(shot=shot, who=name)
            waiting.perform(a)
            self.assertFalse(hasattr(a, "waiting"))
        a = SimpleNamespace(shot="26", who="Junior", F=233, props={".R": 1})
        with self.assertRaises(ValueError):
            waiting.perform(a)
        a.props = {}
        a.clap_gap = np.zeros(a.F)
        with self.assertRaises(ValueError):
            waiting.perform(a)


class PairedCuffs(unittest.TestCase):
    def test_tailoring_affects_the_right_guest_and_each_side_has_its_own_buttons(self):
        z = np.arange(81)[:, None] * 4 + 270
        angle = np.linspace(-np.pi, np.pi, 68, endpoint=False)[None]
        axes = np.array([0.00157, -0.00157, -0.00157])
        a = SimpleNamespace(shot="27", who="Lead", axes=axes)
        controls = {}
        for tag, sign in ((".L", 1), (".R", -1)):
            points = np.stack(
                np.broadcast_arrays(sign * 135 - 27 * np.sin(angle), 21 + 35 * np.cos(angle), z),
                axis=-1,
            )
            cut = points.copy()
            jacket.tailor_panel(a, "Set sleeve" + tag, cut)
            np.testing.assert_array_equal(cut[:-19], points[:-19])
            np.testing.assert_array_equal(cut[..., 2], points[..., 2])
            delta = np.linalg.norm((cut[-1] - points[-1]) * axes, axis=1) * 1000
            np.testing.assert_allclose(delta, pair.patterns("27")["Lead", tag][1], atol=1e-9)
            index = np.argmax(delta)
            controls[tag] = (points[-4, index], cut[-4, index])
            cuff = points[-16:].copy()
            jacket.tailor_panel(a, "Barrel cuff" + tag, cuff)
            self.assertFalse(np.array_equal(cuff, points[-16:]))
        self.assertEqual(a.fitted_cuffs, set(pair.TAGS))
        for old, new in controls.values():
            np.testing.assert_allclose(jacket.move_button(a, "Kissing button", old), new)
            np.testing.assert_array_equal(jacket.move_button(a, "Other", old), old)
        for who in ("Bob", "Pony", "Host"):
            other = SimpleNamespace(who=who, shot="27", axes=axes)
            same = points.copy()
            jacket.tailor_panel(other, "Set sleeve.R", same)
            np.testing.assert_array_equal(points, same)

    def test_a_single_open_or_unfitted_cuff_prevents_photography(self):
        actors = {
            name: SimpleNamespace(
                fitted_cuffs=set(pair.TAGS), sleeve_deltas=dict.fromkeys(pair.TAGS)
            )
            for name in pair.CAST["27"]
        }
        self.assertEqual(pair.confirm(actors, "27"), pair.REVISION)
        actors["Junior"].fitted_cuffs.remove(".R")
        with self.assertRaises(ValueError):
            pair.confirm(actors, "27")
        actors["Junior"].fitted_cuffs.add(".R")
        del actors["Lead"].sleeve_deltas[".L"]
        with self.assertRaises(ValueError):
            pair.confirm(actors, "27")

    def test_broken_pattern_and_mixed_registration(self):
        product = json.loads(pair.pattern_path("27").read_text())
        for who in pair.CAST["27"]:
            right, left = (pair.patterns("27")[who, tag] for tag in pair.TAGS)
            self.assertFalse(np.allclose(right[0], left[0]))
            self.assertFalse(np.allclose(right[1], left[1]))
            section = product["people"][who][".L"]
            for changes in (
                dict(coat_to_shirt_mm=[7] * 16),
                dict(coat_to_arm_mm=[float("nan")] * 17),
                dict(shirt_mm=[[-1] * 17] * 4),
            ):
                with self.assertRaises(ValueError):
                    pair.draft({**section, **changes})
        first = {"Lead": {".R": [dict(tick=37)]}}
        with self.assertRaises(ValueError):
            pair.calibrate("27", first, first)


class WatchFit(unittest.TestCase):
    def test_band_and_wrist_share_a_frame_without_grabbing_the_fingers(self):
        from joints import rigid, zr, point

        rot = zr(np.array([0.0, 0.8, -0.4]))
        trans = np.array([[0.1, 0.0, 0.0], [0.3, -0.4, 0.1], [1.0, 1.0, -0.4]])
        w = np.array([0.005, 0.08, -0.04])
        t = SimpleNamespace(
            rest={"Wrist.L": (w,)},
            D={"Twist.L": rigid(rot, trans)},
            bone=lambda key: np.array([0.0, 0.0, -1.0]),
        )
        p, basis = strap.axes(t)
        np.testing.assert_allclose(p, point(t.D["Twist.L"], w + [0.0, 0.0, -strap.SEAT]))
        np.testing.assert_allclose(np.linalg.det(basis), 1.0)
        pts = w + np.array(
            [[0.040, 0, 0.0068], [0.034, 0, -0.09], [0.044, 0, 0.097], [0.092, 0, 0.0]]
        )
        np.testing.assert_allclose(strap.region(pts, w, t.bone("Twist.L")), [1, 0, 0, 0])

    def test_count_case_markers_band_and_hands(self):
        from cheers_tailoring import WATCH

        self.assertEqual(len(WATCH), 19)
        rows = [dict(tick=i, watch=133) for i in range(1, 4)]
        record = strap.receipt(rows, [1, 2, 3])
        self.assertEqual(strap.check(record, 3), 399)
        with self.assertRaises(ValueError):
            strap.check({**record, "parts": record["parts"][:-1]}, 3)
        rows[-1]["watch"] -= 1
        with self.assertRaises(ValueError):
            strap.receipt(rows, [1, 2, 3])

    def test_original_lift_does_not_import_the_revised_cuffs(self):
        from unittest.mock import patch
        import sweep_sleeve as sleeve

        actor = SimpleNamespace(who="Senior", shot="21")
        q = np.ones((16, 68, 3))
        with patch.object(sleeve, "first_fitting", True):
            jacket.tailor_panel(actor, "Barrel cuff.L", q)
        self.assertFalse(hasattr(actor, "fitted_cuffs"))
        np.testing.assert_array_equal(q, 1)


class Readback(unittest.TestCase):
    def setUp(self):
        self.rig = json.loads(Path(__file__).with_name("kanpai-sweep-rig.json").read_text())
        self.reports = {
            k: json.loads(Path(__file__).with_name(f"kanpai-sweep-cuffs-{k}.json").read_text())
            for k in pair.CAST
        }
        self.takes = {
            k: dict(
                count=LENGTH[k],
                reverse_ticks=list(range(41, 109)) if k == "27" else [],
                applause_pad_ticks=(
                    [*range(95, 108), *range(210, 223), *range(253, 291)] if k == "27" else []
                ),
                settings=[
                    dict(
                        waiting=waiting.REVISION,
                        paired_cuffs=pair.REVISION,
                        first_clap_mm=7.0,
                        raised_pad=True,
                        lantern_load=True,
                        free_hand=gesture.REVISION,
                        tucked_for_clap=True,
                        **({"watch_seat": strap.REVISION} if pair.has_watch(k) else {}),
                    )
                ],
            )
            for k in pair.CAST
        }

    def test_shirt_visibility_on_the_other_side_of_the_chart(self):
        for tag in [".L", ".R"]:
            altered = deepcopy(self.reports["15"])
            altered["shirt"]["sides"][tag]["review"].append([74, 1])
            with self.assertRaisesRegex(ValueError, "armholes"):
                pair.check(altered, "15")
        missing = deepcopy(self.reports["15"])
        del missing["shirt"]
        with self.assertRaisesRegex(ValueError, "both shirt fronts"):
            pair.check(missing, "15")

    def test_doctor_does_not_wear_the_watch_from_the_party(self):
        self.assertTrue(pair.has_watch("21"))
        self.assertIn("Senior", pair.CAST["15"])
        self.assertFalse(pair.has_watch("15"))
        side = self.reports["15"]["people"]["Senior"][".L"]
        self.assertNotIn("watch", side)
        bad = deepcopy(self.takes)
        bad["15"]["settings"][0]["watch_seat"] = strap.REVISION
        with self.assertRaisesRegex(ValueError, "watch"):
            pair.require(bad, self.reports, self.rig)
        side["watch"] = {}
        with self.assertRaisesRegex(ValueError, "watch"):
            pair.check(self.reports["15"], "15")

    def test_desk_report_and_pour_cover_both_wrists(self):
        for k in ("04", "15", "25"):
            draft = json.loads(pair.pattern_path(k).read_text())
            self.assertEqual(pair.check(self.reports[k], k), 2 * len(pair.CAST[k]) * LENGTH[k])
            for name, sides in self.reports[k]["people"].items():
                for tag, d in sides.items():
                    initial = draft["people"][name][tag]["initial_max_mm"]
                    self.assertLess(d["edge_mm"][2], initial[0], (k, name, tag))
                    self.assertLess(d["jacket_to_shirt_mm"][2], initial[1], (k, name, tag))
                    self.assertEqual(d["upper_contact_ticks"], [])
        # The poured sake is in the right hand. The left wrist hangs
        # nearly 10 cm behind the lip. It must stay inside the cuff.
        from sweep_table import ARM_SUPPORT, arm_support

        self.assertEqual(arm_support("26", "Senior"), "resting")
        self.assertEqual(arm_support("05", "Host"), "arm")
        self.assertLess(ARM_SUPPORT[arm_support("25", "Lead")][0], 0.04)
        self.assertLess(self.reports["25"]["people"]["Lead"][".L"]["edge_mm"][2], 12.0)

    def test_one_old_frame_or_missed_cue_is_rejected(self):
        pair.require(self.takes, self.reports, self.rig)
        for k in self.takes:
            bad = deepcopy(self.takes)
            bad[k]["settings"].append({})
            with self.assertRaises(ValueError):
                pair.require(bad, self.reports, self.rig)
        self.rig["26"]["actors"]["Senior"]["applause"]["from_tick"] = 208
        with self.assertRaises(ValueError):
            pair.require(self.takes, self.reports, self.rig)

    def test_just_the_first_clap_at_the_register(self):
        from sweep_motion import first_clap_trim

        bob = SimpleNamespace(shot="29a", who="Bob", F=LENGTH["29a"])
        d = first_clap_trim(bob)
        self.assertEqual((np.flatnonzero(d[:, 0]) + 1).tolist(), list(range(85, 93)))
        self.assertAlmostEqual(d[:, 0].max(), 0.0035)
        self.assertFalse(np.any(d[:, 1:]))
        self.assertLess(np.max(abs(np.diff(d[:, 0]))), 0.0014)
        for k, who in (("27", "Bob"), ("29a", "Junior"), ("29a", "Pony")):
            self.assertIsNone(first_clap_trim(SimpleNamespace(shot=k, who=who)))
        self.takes["29a"]["settings"][0].pop("first_clap_mm")
        with self.assertRaisesRegex(ValueError, "register"):
            pair.require(self.takes, self.reports, self.rig)

    def test_birthday_underarm_is_local_to_three_phrases(self):
        from sweep_sleeve import applause_pad, applause_load

        t = np.arange(1, 291)
        load = applause_load(t)
        self.assertEqual(list(t[load > 0]), self.takes["27"]["applause_pad_ticks"])
        self.assertLess(np.abs(np.diff(load)).max(), 0.25)
        np.testing.assert_array_equal(
            load[np.array([101, 216, 259, 260, 261, 262, 272, 273, 274, 276, 285, 287]) - 1], 1.0
        )
        v = applause_pad(np.array([[-0.027, 0.0, -0.056], [-0.027, 0.0, -0.16], [0.02, 0, -0.21]]))
        self.assertLessEqual(np.linalg.norm(v[0]), 0.0065)
        np.testing.assert_array_equal(v[1:], 0)
        self.takes["27"]["applause_pad_ticks"].remove(259)
        with self.assertRaisesRegex(ValueError, "upper arm"):
            pair.require(self.takes, self.reports, self.rig)

    def test_reverse_without_foreground_hands(self):
        self.takes["27"]["reverse_ticks"].remove(41)
        with self.assertRaisesRegex(ValueError, "reverse angle"):
            pair.require(self.takes, self.reports, self.rig)

    def test_one_old_empty_hand_is_not_a_new_toast(self):
        old = deepcopy(self.takes)
        old["21"]["settings"].append(dict(old["21"]["settings"][0], free_hand="preview"))
        with self.assertRaisesRegex(ValueError, "free hands"):
            pair.require(old, self.reports, self.rig)
        hands = {name: actor["free_hand"] for name, actor in self.rig["21"]["actors"].items()}
        self.assertEqual(gesture.check(hands), gesture.REVISION)
        self.assertEqual(sum(len(r["arms"]) for r in hands.values()), 7)
        misplaced = deepcopy(hands)
        arm = misplaced["Lead"]["arms"]
        arm[".R"] = arm.pop(".L")
        with self.assertRaisesRegex(ValueError, "side carrying"):
            gesture.check(misplaced)
        for key, bad in (("anchor_mm", 1), ("extra_step_mm", float("nan")), ("roll_deg", 70)):
            hand = deepcopy(hands)
            hand["Senior"]["arms"][".R"][key] = bad
            with self.assertRaises(ValueError):
                gesture.check(hand)

    def test_hidden_shirt_checked_on_both_sides_at_cake_and_applause(self):
        for shot in ("26", "27"):
            takes = deepcopy(self.takes)
            del takes[shot]["settings"][0]["tucked_for_clap"]
            with self.assertRaisesRegex(ValueError, "shirt during applause"):
                pair.require(takes, self.reports, self.rig)
            for tag in (".R", ".L"):
                one = deepcopy(self.reports[shot])
                one["shirt"]["sides"][tag]["review"] = [[201, 1]]
                with self.assertRaisesRegex(ValueError, "both armholes"):
                    pair.check(one, shot)

    def test_the_pink_sleeve_load_is_local_in_space_and_time(self):
        from sweep_sleeve import landing_load, triceps_pad

        tick = np.arange(1, 226)
        weights = landing_load(tick)
        self.assertEqual(weights.min(), 0)
        self.assertEqual(weights.max(), 1)
        np.testing.assert_array_equal(weights[(tick <= 154) | (tick >= 190)], 0)
        np.testing.assert_array_equal(weights[(tick >= 166) & (tick <= 178)], 1)
        self.assertLess(abs(np.diff(weights)).max(), 0.13)
        axis = np.array([0.0412, 0.0082, -0.1961])
        points = np.array([[0.05438, -0.00616, -0.12392], axis, axis * 1.5, [0.0, 0.0, 0.0]])
        d = triceps_pad(points, axis)
        np.testing.assert_array_equal(d[1:], 0)
        self.assertAlmostEqual(np.linalg.norm(d[0]), 0.00275)
        np.testing.assert_allclose(d @ axis, 0, atol=1e-12)
        self.assertLess(d[0] @ points[0], 0)
        self.takes["21"]["settings"][0].pop("lantern_load")
        with self.assertRaisesRegex(ValueError, "lantern sleeve"):
            pair.require(self.takes, self.reports, self.rig)

    def test_gathered_cuff_releases_before_the_second_jump(self):
        from sweep_sleeve import gathered_load, gathered_pad

        tick = np.arange(1, 226)
        w = gathered_load(tick)
        np.testing.assert_array_equal(w[(tick <= 40) | (tick >= 68)], 0)
        np.testing.assert_array_equal(w[(tick >= 50) & (tick <= 58)], 1)
        self.assertLess(np.abs(np.diff(w)).max(), 0.16)
        axis = np.array([0.0412, 0.0082, -0.1961])
        pos = np.array(
            [[0.05438, -0.00616, -0.12392], [0.0028, -0.0065, -0.1368], axis * 1.5, [0.0, 0.0, 0.0]]
        )
        d = gathered_pad(pos, axis)
        np.testing.assert_allclose(d @ axis, 0, atol=1e-12)
        self.assertLess(d[0, 0], -0.005)
        self.assertGreater(d[1, 0], 0.005)
        np.testing.assert_array_equal(d[2:], 0)

    def test_left_lantern_checks_surfaces_beyond_the_four_sections(self):
        from sweep_sections import lantern_review

        rows = [dict(tick=i, lantern={"outer": 0, "lining": 0}) for i in range(1, 226)]
        self.assertFalse(lantern_review(rows))
        rows[171]["lantern"]["lining"] = 1
        self.assertEqual(lantern_review(rows), [[172, {"outer": 0, "lining": 1}]])
        rows[0]["lantern"].pop("outer")
        with self.assertRaises(ValueError):
            lantern_review(rows)

    def test_a_hidden_upper_arm_contact_cannot_pass_the_film_check(self):
        old = self.reports["27"]["people"]["Junior"][".L"]
        old.update(upper_contact_ticks=[101, 259], closest_upper_contact_mm=308.9)
        with self.assertRaisesRegex(ValueError, "inside the upper sleeve"):
            pair.require(self.takes, self.reports, self.rig)

    def test_shoulder_pad_ends_before_the_elbow(self):
        from sweep_sleeve import shoulder_pad

        p = np.array(
            [
                [-0.015, -0.04, -0.028],
                [-0.015, -0.04, -0.135],
                [-0.015, -0.04, -0.402],
                [0.04, 0.04, -0.028],
            ]
        )
        d = shoulder_pad(p)
        self.assertTrue(0.0059 < np.linalg.norm(d[0]) <= 0.006)
        np.testing.assert_array_equal(d[1:3], 0)
        self.assertLess(np.linalg.norm(d[3]), 1e-8)
        self.takes["21"]["settings"][0].pop("raised_pad")
        with self.assertRaisesRegex(ValueError, "carrying shoulder"):
            pair.require(self.takes, self.reports, self.rig)

    def test_elbow_does_not_cross_the_sleeve_on_landing(self):
        self.rig["21"]["actors"]["Senior"]["arms"][".R"]["elbow_deg"] = 133.08
        with self.assertRaisesRegex(ValueError, "elbow on landing"):
            pair.require(self.takes, self.reports, self.rig)

    def test_wish_releases_before_first_clap(self):
        from sweep_table import table_arm

        side, weight = table_arm(SimpleNamespace(shot="26", F=LENGTH["26"]))
        self.assertLess(side[1], 0)
        np.testing.assert_array_equal(weight[:172], 1)
        np.testing.assert_array_equal(weight[199:], 0)
        self.assertTrue(np.all(np.diff(weight[171:200]) < 0))
        self.assertLess(np.max(np.abs(np.diff(weight))), 0.06)
        self.rig["26"]["actors"]["Senior"]["arms"][".L"]["elbow_deg"] = 140.04
        with self.assertRaisesRegex(ValueError, "elbow path"):
            pair.require(self.takes, self.reports, self.rig)

    def test_measurement_must_be_finite_full_and_clear_of_the_wrist(self):
        for k, report in self.reports.items():
            self.assertEqual(pair.check(report, k), 2 * LENGTH[k] * len(pair.CAST[k]))
            for patch in (
                dict(checked=LENGTH[k] - 1),
                dict(ticks=[2, LENGTH[k]]),
                dict(edge_mm=[1, 2, float("nan")]),
                dict(upper_contact_ticks=[3], closest_upper_contact_mm=149),
                dict(upper_contact_ticks=[-2], closest_upper_contact_mm=212),
            ):
                for who in pair.CAST[k]:
                    for side in (".R", ".L"):
                        bad = deepcopy(report)
                        bad["people"][who][side].update(patch)
                        with self.subTest(shot=k, actor=who, side=side, patch=patch):
                            with self.assertRaises(ValueError):
                                pair.check(bad, k)
            for who in pair.CAST[k]:
                bad = deepcopy(report)
                del bad["people"][who][".L"]
                with self.assertRaises(ValueError):
                    pair.check(bad, k)

    def test_bilateral_claps_and_props_are_independent(self):
        wait = self.reports["26"]["place_setting"]
        self.assertEqual(meal.check(wait), 202710)
        for changes in (
            dict(touch=[1]),
            dict(trials=0),
            dict(bilateral=0),
            dict(min_skin_height_mm=-1),
            dict(near_mm={}),
        ):
            bad = deepcopy(wait)
            bad["Junior"].update(changes)
            with self.assertRaises(ValueError):
                meal.check(bad)
