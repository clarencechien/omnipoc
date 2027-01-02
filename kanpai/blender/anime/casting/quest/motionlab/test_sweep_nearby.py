"""Regression checks on the free arms and seats beside the lead role."""

import copy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
import numpy as np
import sweep_nearby as nearby
import sweep_spacing as spacing
from joints import T, length, xr
from score import LENGTH
import sweep_candidates as candidates


class Neighbours(unittest.TestCase):
    def test_quad_diagonal_can_change_between_two_poses_with_the_same_vertex_count(self):
        class Collection:
            def __init__(self, values):
                self.values = np.asarray(values)

            def __len__(self):
                return len(self.values)

            def foreach_get(self, key, out):
                if key not in ("co", "vertices"):
                    raise AssertionError(key)
                out[:] = self.values.ravel()

        m = SimpleNamespace(vertices=Collection([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]]))
        mesh = SimpleNamespace(evaluated_get=lambda graph: SimpleNamespace(data=m))
        sample = nearby.DeformedTriangles()
        for diagonal in ([[0, 1, 2], [2, 3, 0]], [[1, 2, 3], [3, 0, 1]]):
            m.loop_triangles = Collection(diagonal)
            points = sample.read(mesh, None)
            np.testing.assert_array_equal(points, m.vertices.values)
            np.testing.assert_array_equal(sample.polys, diagonal)

    def test_room_for_applause_is_in_world_space_and_only_affects_the_outer_seats(self):
        world = np.tile(np.eye(4), (218, 1, 1))
        cast = {}
        for who in ("Junior", "Senior", "Host", "Lead"):
            t = SimpleNamespace(who=who, shot="10", world=world, seated=who != "Host", props={})
            spacing.seat(t)
            cast[who] = SimpleNamespace(take=t)
            if who in spacing.SEATS:
                delta = world.copy()
                delta[:, 0, 3] = spacing.SEATS[who]
                np.testing.assert_array_equal(t.world, delta)
            else:
                self.assertIs(t.world, world)
        np.testing.assert_array_equal(world[:, 0, 3], 0)
        for n in (0, 1):
            cast["Senior"].clap_layers = n
            with self.assertRaisesRegex(ValueError, "right lapel"):
                spacing.check_cast("10", cast)
        cast["Senior"].clap_layers = 2
        self.assertEqual(spacing.check_cast("10", cast), spacing.settings("10"))
        self.assertEqual(spacing.reverse(61), 1)
        self.assertEqual(spacing.reverse(62), spacing.REVERSE)
        self.assertEqual(spacing.reverse(62), spacing.reverse(218))
        del cast["Senior"].take.cake_lens
        with self.assertRaises(ValueError):
            spacing.check_cast("10", cast)

    def test_board_fingers_stay_put_until_release_and_only_the_free_hand_moves(self):
        count = LENGTH["20"]
        frame = np.tile(np.eye(4), (count, 1, 1))
        frame[:, :3, :3] = xr(np.linspace(0.05, 0.34, count))
        t = SimpleNamespace(F=count, who="Senior", shot="20", world=frame, sign=-1, props={})
        sh = np.zeros((count, 3))
        e = sh + [0.13, -0.17, -0.12]
        w = e + [0.02, -0.16, 0.15]
        self.assertIsNone(spacing.pass_by(t, ".R", sh, e, w))
        corrected, goal, turn = spacing.pass_by(t, ".L", sh, e, w)
        np.testing.assert_allclose(length(sh - e), length(sh - corrected), atol=1e-12)
        np.testing.assert_allclose(length(w - e), length(goal - corrected), atol=1e-12)
        np.testing.assert_allclose(goal[:46], w[:46], atol=1e-12)
        np.testing.assert_allclose(goal[77:], w[77:], atol=1e-12)
        np.testing.assert_allclose(corrected[77:], e[77:], atol=1e-12)
        np.testing.assert_allclose(T(turn) @ turn, np.tile(np.eye(3), (count, 1, 1)), atol=1e-12)
        self.assertGreater(length(goal - w)[61], 0.05)
        t.props = {".L": "prop"}
        with self.assertRaises(ValueError):
            spacing.pass_by(t, ".L", sh, e, w)
        t.props = {}
        t.sign = 1
        with self.assertRaises(ValueError):
            spacing.pass_by(t, ".L", sh, e, w)

    def test_spacing_must_reach_every_segment_of_the_actual_cut(self):
        for k in spacing.REVISED:
            cfg = {"spacing": spacing.settings(k)}
            spacing.require_settings(k, [cfg, cfg])
            for invalid in ([], [{}], [cfg, {}], [cfg, {"spacing": {}}]):
                with self.assertRaises(ValueError):
                    spacing.require_settings(k, invalid)

    def test_pair_coverage_includes_prop_shells_and_cannot_drop_one_frame(self):
        self.assertEqual(nearby.expected("20")["Pony.R/Senior.L"], [5, 26])
        self.assertEqual(nearby.expected("11")["Lead.R/Junior.L"], [14, 14])
        for k in nearby.PAIRS:
            row = dict(
                shot=k, ticks=list(range(1, LENGTH[k] + 1)), coverage=nearby.expected(k), hits=[]
            )
            self.assertGreater(nearby.total(row, k), 0)
            for case in [
                dict(row, ticks=row["ticks"][1:]),
                dict(row, coverage={}),
                dict(row, hits=[[1]]),
            ]:
                with self.assertRaises(ValueError):
                    nearby.total(case, k)
            with self.assertRaises(ValueError):
                nearby.total(row, k, before=True)

    def test_crowd_report_keeps_both_sides_and_distinguishes_untested_from_zero(self):
        from sweep_coverage import neighbours

        data = json.loads(Path(__file__).with_name("kanpai-sweep-nearby.json").read_bytes())
        result = neighbours(data)
        self.assertEqual(sum(line.startswith("| ") for line in result), 11)
        self.assertIn("| 10 | 男主角右臂、後輩左臂 | 218 格 | 25 格 | 00:48.48 | 0 格 |", result)
        self.assertIn("| 10 | 男主角左臂、前輩右臂 | 218 格 | 103 格 | 00:48.16 | 0 格 |", result)
        self.assertIn("| 20 | 馬尾女生右臂、前輩左臂 | 124 格 | 26 格 | 01:43.40 | 0 格 |", result)
        self.assertIn("| 20 | 短髮女生右臂、後輩左臂 | 124 格 | 0 格 | — | 0 格 |", result)
        self.assertIn("| 11 | 男主角右臂、後輩左臂 | 116 格 | — | — | 0 格 |", result)
        self.assertIn("逐對加總有 154 格", result[-2])
        self.assertIn("合併後共 142 格", result[-2])
        data["dressed"]["10"]["ticks"].pop()
        with self.assertRaises(ValueError):
            neighbours(data)

    def test_control_cannot_count_a_hit_twice_or_put_it_on_the_striking_hand(self):
        row = dict(
            shot="20", ticks=list(range(1, LENGTH["20"] + 1)), coverage=nearby.expected("20")
        )
        collision = [62, "Pony.R", "Senior.L", "Arm", "lining", 131]
        self.assertEqual(nearby.total(dict(row, hits=[collision]), "20", before=True), 1)
        for hits in [
            [collision, collision],
            [[0, *collision[1:]]],
            [[62, "Pony.L", "Senior.R", *collision[3:]]],
            [[*collision[:-1], 0]],
        ]:
            with self.assertRaises(ValueError):
                nearby.total(dict(row, hits=hits), "20", before=True)

    def test_proxy_is_only_a_request_for_a_mesh_check(self):
        a = np.zeros((3, 1, 3))
        b = a.copy()
        b[:, 0, 0] = [62, 25, 143]
        q = candidates.nearest((a, np.array([23]), ["palm"]), (b, np.array([13]), ["finger"]))
        self.assertEqual(q, {"palm/finger": [(2, 25.0, -11.0)]})
        rows = {k: {} for k in candidates.ENSEMBLES}
        rows["20"]["Senior.R/Pony.L"] = dict(ticks=[2], deepest_tick=2, proxy_mm=-11.0)
        candidates.verify(rows)
        rows["20"]["Senior.R/Pony.R"] = rows["20"]["Senior.R/Pony.L"]
        with self.assertRaises(ValueError):
            candidates.verify(rows)

    def test_local_tuck_at_the_board_keeps_the_collar_and_opposite_arm_fixed(self):
        import sweep_shirt as shirt

        center = np.array([0.18, -0.1, 1.3])
        step = [
            shirt.BOARD_CENTER,
            shirt.BOARD_CENTER + [0.026, 0, 0],
            shirt.BOARD_CENTER + [0, 0.082, 0],
            [0, 0, 0.25],
            [-0.2, 0, 0.12],
        ]
        inset = shirt.board_tuck(center + np.array(step), center)
        np.testing.assert_allclose(inset, [0.001, 0.0005, 0, 0, 0], atol=1e-10)
        actor = SimpleNamespace(take=SimpleNamespace(pass_free=spacing.BOARD), board_tuck=1)
        with self.assertRaises(ValueError):
            spacing.check_cast("20", {"Senior": actor})
        actor.board_tuck = 2
        self.assertEqual(spacing.check_cast("20", {"Senior": actor})["underarm_mm"], 1.0)

    def test_camera_patch_sees_the_actual_seam(self):
        hits = {
            "Set sleeve.L | Senior": 354,
            "Sleeve seam.L": 11,
            "Coat forepart.L | Senior": 195,
            "Background": 25,
            "Sleeve insertion.L": 24,
        }
        spacing.check_seam(hits)
        for altered in (
            {"Background": 609},
            {"Set sleeve.L | Senior": 450, "Coat forepart.L | Senior": 159},
            {**hits, "Background": 24, "Shirt front.L | Senior": 1},
        ):
            with self.assertRaises(ValueError):
                spacing.check_seam(altered)

    def test_short_reel_is_bound_to_the_full_captionless_take_not_just_the_card(self):
        import sweep_quality as quality
        from score import BOUNDS

        keys = ["03", "21"]
        master = dict(
            sha256="current", source_sha256="old", replaced=keys, retakes={k: {} for k in keys}
        )
        clips = {"03": "a" * 64, "21": "b" * 64}
        reel = dict(
            all_before_lyrics=dict(prints=clips),
            cards=[dict(shot=k) for k in [*keys, "21"]],
            sources=["old", "current"],
        )
        data = {
            k: dict(
                start=BOUNDS[k][0],
                count=LENGTH[k],
                raw_sha256=sig,
                minimum=0.91,
                mean=0.95,
                lowest_tick=LENGTH[k],
            )
            for k, sig in clips.items()
        }
        data["21"].update(minimum=0.90, mean=0.97)
        n = sum(LENGTH[k] for k in keys)
        metrics = dict(
            metric=quality.METRIC,
            movie_sha256="current",
            frames=n,
            shots=data,
            mean=round((0.95 * 102 + 0.97 * 225) / n, 5),
        )
        self.assertEqual(quality.crosscheck(metrics, reel, master), "21")
        for mutate in [
            lambda info, cut: cut["cards"].pop(0),
            lambda info, cut: cut["sources"].reverse(),
            lambda info, cut: cut["all_before_lyrics"]["prints"].update({"21": "a" * 64}),
            lambda info, cut: info.update(movie_sha256="old"),
            lambda info, cut: info.update(frames=n - 1),
            lambda info, cut: info.update(mean=0.96),
            lambda info, cut: info["shots"]["03"].update(start=390),
            lambda info, cut: info["shots"]["03"].update(lowest_tick=103),
            lambda info, cut: info["shots"]["03"].update(mean=float("nan")),
            lambda info, cut: info["shots"]["21"].update(count=224),
        ]:
            info = copy.deepcopy(metrics)
            cut = copy.deepcopy(reel)
            mutate(info, cut)
            with self.assertRaises(ValueError):
                quality.crosscheck(info, cut, master)

    def test_decode_comparison_measures_only_consecutive_frame_pairs(self):
        from sweep_quality import summary

        frame = "n:1 Y:0.99 U:1.0 V:1.0 All:0.993211 (21.68)"
        second = "n:2 Y:0.98 U:0.99 V:0.99 All:0.984211 (18.02)"
        self.assertEqual(
            summary([frame, second], 2),
            dict(count=2, minimum=0.984211, lowest_tick=2, mean=0.988711),
        )
        for rows in (
            [frame],
            [frame, frame],
            [second, frame],
            [frame, second.replace("0.984211", "nan")],
        ):
            with self.assertRaises(ValueError):
                summary(rows, 2)

    def test_dressed_receipts_must_include_the_recorded_earlier_collisions(self):
        info = json.loads(Path(__file__).with_name("kanpai-sweep-nearby.json").read_bytes())
        takes = {k: dict(settings=[dict(spacing=spacing.settings(k))]) for k in spacing.REVISED}
        applauders = json.loads(Path(__file__).with_name("kanpai-sweep-applause.json").read_bytes())
        self.assertIn("相鄰角色", nearby.require(takes, info, applauders))
        changed = copy.deepcopy(applauders)
        changed["Senior"]["armholes"]["sides"][".L"]["review"] = [[84, 1]]
        with self.assertRaises(ValueError):
            nearby.require(takes, info, changed)
        changed = copy.deepcopy(info)
        changed["cake_seam"]["before"]["sides"][".R"]["review"].clear()
        with self.assertRaisesRegex(ValueError, "side of the shirt"):
            nearby.check(changed)
        changed = copy.deepcopy(info)
        changed["cake_seam"]["dressed"]["sides"][".R"]["tested"] += 1
        with self.assertRaisesRegex(ValueError, "same birthday fitting"):
            nearby.require(takes, changed, applauders)
        self.assertEqual(nearby.total(info["before"]["20"], "20", before=True), 26)
        for k in spacing.REVISED:
            changed = copy.deepcopy(info)
            changed["before"][k]["hits"].clear()
            with self.assertRaises(ValueError):
                nearby.check(changed)
            changed = copy.deepcopy(info)
            changed["dressed"][k]["ticks"].pop()
            with self.assertRaises(ValueError):
                nearby.check(changed)
            changed = copy.deepcopy(takes)
            changed[k]["settings"].append({})
            with self.assertRaises(ValueError):
                nearby.require(changed, info, applauders)
