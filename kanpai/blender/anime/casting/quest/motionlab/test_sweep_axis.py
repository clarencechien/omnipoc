"""Exercise the registered 3D humerus and the delivery receipt without Blender."""

from copy import deepcopy
from types import SimpleNamespace
import unittest

import numpy as np
from score import LENGTH
import sweep_stage
import sweep_axis as axis


def torus(y):
    angle = 2 * np.pi * np.arange(64) / 64
    x = 0.036 * np.cos(angle)
    return [
        np.column_stack((x, y + np.sin(angle) * 0.031, np.full_like(x, 0.27 * f)))
        for f in axis.STATIONS
    ]


class Humerus(unittest.TestCase):
    def test_good_cloth_gap_does_not_imply_good_rigging(self):
        from sweep_sections import compare

        # Move skin and jacket together by 55 mm. The inter-layer gap is
        # invariant but the skin now misses the bone at every station.
        gap = compare(np.full(32, 36.0), np.full(32, 43.0))
        self.assertEqual(gap["minimum_gap_mm"], 7)
        self.assertEqual(gap["cloth_before_skin"], 0)
        for displacement, drops in ((0.0, 0), (0.055, 11)):
            test = axis.offsets(np.zeros(3), np.array([0.0, 0.0, 0.27]), torus(displacement))
            self.assertEqual(axis.peak(test)[1:], [1000 * displacement, drops])

    def test_axis_uses_world_metres_in_both_directions(self):
        r = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])
        offset = np.array([0.45, 1.9, -3.6])
        rings = [offset + a @ r for a in torus(0.007)]
        start = offset
        end = offset + np.array([0.0, 0.0, 0.27]) @ r
        for a, b in ((start, end), (end, start)):
            self.assertEqual(axis.peak(axis.offsets(a, b, rings))[1:], [7, 0])

    def test_invalid_surface_or_humerus_is_not_a_zero(self):
        end = np.array([0.0, 0.0, 0.27])
        bad = torus(0.0)
        bad[2][1, 1] = np.nan
        for rings, stop in ((torus(0.0)[:-1], end), (torus(0.0), np.zeros(3)), (bad, end)):
            with self.assertRaises(ValueError):
                axis.offsets(np.zeros(3), stop, rings)
        with self.assertRaises(ValueError):
            axis.peak([(0.3, np.nan, 33, 45)] * 11)

    def test_scoped_fitting_cannot_change_the_jump_or_an_adjacent_guest(self):
        guest = SimpleNamespace(shot="10", who="Junior")
        other = SimpleNamespace(shot="10", who="Senior")
        self.assertIsNone(axis.pattern(guest))
        with sweep_stage.fitting("10"):
            expected = axis.FITS["10"]["Junior"]
            self.assertEqual(axis.pattern(guest), expected)
            self.assertIsNone(axis.pattern(other))
            with axis.fitting(None):
                self.assertIsNone(axis.pattern(guest))
            self.assertEqual(axis.pattern(guest), expected)
            with sweep_stage.fitting("21"):
                self.assertIsNone(axis.pattern(guest))
        self.assertIsNone(axis.pattern(guest))

    def test_cloth_and_upper_arm_had_opposite_conventions(self):
        suit = axis.FITS["26"]["Lead"]
        self.assertEqual(suit.yoke()[1], suit.right.chest)
        self.assertEqual(suit.allowance()[0], suit.right.ease)
        self.assertNotEqual(suit.left.chest, suit.right.chest)
        self.assertEqual(suit.side(".L").cap, 0.0)
        with self.assertRaises(ValueError):
            suit.side(".X")
        for gains in ((2, 0.03, 1), (0, 0.25, 0), (0, 0.02, np.nan)):
            with self.assertRaises(ValueError):
                axis.Sleeve(*gains)

    def test_missing_turned_edge_or_either_layer_fails(self):
        k, who = "10", "Junior"
        p = axis.FITS[k][who]
        t = SimpleNamespace(axis_cap={s: p.side(s).cap for s in axis.SIDES})
        a = SimpleNamespace(
            shot=k,
            who=who,
            axis_inset=p.allowance(),
            axis_skin=p.yoke(),
            invite_liner=True,
            turned_root=set(axis.SIDES),
            take=t,
        )
        self.assertEqual(axis.confirm(k, {who: a}), axis.profile(k))
        for name in ("turned_root", "axis_inset", "axis_skin", "invite_liner"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                bad = deepcopy(a)
                setattr(bad, name, None)
                axis.confirm(k, {who: bad})
        t.axis_cap.pop(".L")
        with self.assertRaises(ValueError):
            axis.confirm(k, {who: a})

    def test_entire_render_must_use_the_same_fitting(self):
        k = "27"
        record = dict(
            config=dict(humerus=axis.profile(k)),
            upper_arm={n + s: [0.4, 4, 0] for n in axis.FITS[k] for s in axis.SIDES},
        )
        rows = [dict(deepcopy(record), index=i) for i in range(1, LENGTH[k] + 1)]
        rows[90]["upper_arm"]["Junior.L"] = [0.25, 9.375, 0]
        log = axis.summary(k, rows)
        self.assertEqual(log["Junior.L"]["tick"], 91)
        self.assertEqual(log["Lead.R"]["rings"], 11 * LENGTH[k])
        self.assertFalse(axis.summary("21", rows))
        for token in [None, [0.4, np.nan, 0], [0.4, 27, 0], [0.48, 7, 0], [0.3, 7, 1]]:
            with self.assertRaises(ValueError):
                bad = deepcopy(record)
                if token is None:
                    bad["upper_arm"].pop("Junior.R")
                else:
                    bad["upper_arm"]["Junior.R"] = token
                axis.check_frame(k, bad)
        with self.assertRaises(ValueError):
            axis.summary(k, rows[:-1])
        rows[49]["config"].clear()
        with self.assertRaises(ValueError):
            axis.summary(k, rows)


class Armhole(unittest.TestCase):
    def test_inner_overlap_does_not_form_a_lip_on_the_crown(self):
        from sweep_shirt import underlap

        base = np.zeros((8, 68, 3))
        base[:, :, 0] = np.arange(8)[:, None] * 0.01
        panel = underlap(base, inside=True)
        self.assertAlmostEqual(panel[0, 17, 0], -0.008, places=6)
        np.testing.assert_allclose(panel[:, 51], base[:, 51])
        np.testing.assert_allclose(panel[4:], base[4:])
        self.assertTrue(np.allclose(underlap(base)[0, :, 0], -0.008))

    def test_evidence_keeps_the_visible_lining_and_same_window(self):
        import sweep_armhole as seam

        k = "10"
        data = dict(
            shot=k,
            tick=74,
            window=list(seam.WINDOW),
            profile=axis.profile(k),
            test={
                "flat": dict(
                    surfaces={
                        "Set sleeve.L": 499,
                        "Coat forepart.L": 460,
                        "Lining | Set sleeve.L": 1,
                    },
                    back=[[312, 393]],
                ),
                "turned": dict(surfaces={"Set sleeve.L": 500, "Coat forepart.L": 460}, back=[]),
            },
        )
        self.assertEqual(seam.check(data), 1)
        for field in ("flat", "turned"):
            broken = deepcopy(data)
            broken["test"][field] = data["test"]["turned" if field == "flat" else "flat"]
            with self.assertRaises(ValueError):
                seam.check(broken)

    def test_review_table_uses_the_emitted_peak_and_complete_ranges(self):
        import json
        from pathlib import Path
        import sweep_axis_check as audit

        record = json.loads(Path(__file__).with_name("kanpai-sweep-axis.json").read_bytes())
        items = [record["recoil"], *record["fits"].values()]
        self.assertEqual(audit.assemble(items), record)
        with self.assertRaises(ValueError):
            audit.assemble(items + items[:1])
        wrong = deepcopy(record)
        wrong["recoil"]["checked"]["ticks"].pop()
        with self.assertRaises(ValueError):
            audit.require(None, wrong)
        bad = deepcopy(record)
        bad["fits"]["29a:Junior"]["profile"]["cast"]["Junior"][".R"][1] = 0.082
        with self.assertRaises(ValueError):
            audit.require(None, bad)

    def test_both_inner_elbows_on_recoil(self):
        import sweep_rally as rally

        inner = np.array([[-0.029, -0.012, 0], [0.029, 0.012, 0], [-0.029, -0.012, 0.11]])
        np.testing.assert_allclose(rally.inner_left(inner), [1, 0, 0])
        actor = SimpleNamespace(
            shot="20", who="Junior", cheer_folds=rally.GUEST_FOLDS.copy(), cheer_shell=True
        )
        self.assertEqual(rally.guest(actor), rally.GUEST_FOLDS)
        actor.cheer_folds.pop(".L")
        with self.assertRaises(ValueError):
            rally.guest(actor)

    def test_accept_both_sheets_only_after_each_frame(self):
        import sweep_axis_check as check

        k = "09"
        n = LENGTH[k]
        frames = check.anchors(k)
        layer = dict(
            rays=128 * n,
            paired=128 * n - 1,
            least_paired=31,
            fabric_missing=1,
            skin_missing=0,
            review=[],
            cloth_before_skin=0,
            closest_mm_tick_station=[2.341, 37, 0.35],
        )
        landmark = dict(
            frames=len(frames),
            rings=len(frames) * 11,
            station=0.3,
            frame=frames[-1],
            max_offset_mm=44,
            matched=[[i, 42, 44] for i in frames],
            beyond=17,
        )
        fixed = dict(
            frames=n,
            rings=11 * n,
            max_offset_mm=9.0,
            station=0.7,
            frame=n,
            beyond=0,
            matched=[[i, 6, 9] for i in frames],
            layers={k: layer.copy() for k in ("lining", "outer")},
            fabric=[],
            self=[],
        )
        record = dict(control=landmark, fitted=fixed)

        def verify(r):
            return check.check_arm(k, "Junior", ".L", r)

        self.assertEqual(verify(record), fixed)
        for problem in (
            dict(rings=(n - 1) * 11),
            dict(fabric=[[36, 3]]),
            dict(self=[[16, 3]]),
            dict(beyond=1),
            dict(peak=90, max_offset_mm=27.0),
        ):
            broken = deepcopy(record)
            broken["fitted"].update(problem)
            with self.assertRaises(ValueError):
                verify(broken)
        for paired, misses in ((26, 6), (30, 1), (32, 2)):
            broken = deepcopy(record)
            broken["fitted"]["layers"]["outer"].update(
                least_paired=paired, fabric_missing=misses, paired=128 * n - misses
            )
            with self.assertRaises(ValueError):
                verify(broken)
        for field in ("skin_missing", "fabric_missing", "cloth_before_skin", "review"):
            broken = deepcopy(record)
            broken["fitted"]["layers"]["lining"][field] = 15
            with self.assertRaises(ValueError):
                verify(broken)


if __name__ == "__main__":
    unittest.main()
