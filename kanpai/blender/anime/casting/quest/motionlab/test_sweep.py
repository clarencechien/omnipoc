"""Contracts for episode-wide retakes and the non-flat foot solve.

Pure Python, no Cycles dependency. KANPAI_SWEEP may point at the local
work directory to include the actual subframe performances and shoes.
"""

import os
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
import numpy as np

import sweep_audit as audit
import sweep_gait as gait
import sweep_motion as motion
import sweep_render as render
import sweep_stage as stage
import sweep_table as table
from joints import mul, length, xr
from score import LENGTH
from blocking import Take

ROOT = os.getenv("KANPAI_SWEEP")


class Frames(unittest.TestCase):
    def test_only_drop_exr_zip_with_room_in_shared_memory(self):
        from unittest.mock import Mock, patch

        scene = SimpleNamespace(
            render=SimpleNamespace(image_settings=SimpleNamespace(exr_codec="ZIP")),
            node_tree=SimpleNamespace(
                nodes={"Contact signals": SimpleNamespace(format=SimpleNamespace(exr_codec="ZIP"))}
            ),
        )
        tmp = Path("/dev/shm/sweep-trial")
        guides = Mock()
        with patch.dict("sys.modules", {"light": SimpleNamespace(guides=guides)}), patch.object(
            render.shutil, "disk_usage"
        ) as space:
            render.temporary_passes(scene, Path("/tmp/sweep-trial"))
            space.assert_not_called()
            guides.assert_not_called()
            for mb, codec in ((512, "NONE"), (511, "ZIP")):
                space.return_value = SimpleNamespace(free=mb * 1024**2)
                render.temporary_passes(scene, tmp)
                guides.assert_called_with(scene, tmp)
                self.assertEqual(scene.render.image_settings.exr_codec, codec)
                self.assertEqual(scene.node_tree.nodes["Contact signals"].format.exr_codec, codec)

    def test_continuous_intro_audio_and_separate_excerpts(self):
        from cut_motion import music

        continuous = music({"02": None, "03": None})
        self.assertEqual(continuous, music(iter(["02", "03"])))
        self.assertIn("atrim=start=9.7200:end=19.6400", continuous)
        self.assertEqual(continuous.count("afade"), 2)
        self.assertEqual(music(["02", "03", "10"]).count("atrim"), 2)
        self.assertEqual(music(["03", "02"]).count("atrim"), 2)
        with self.assertRaises(ValueError):
            music([])

    def test_can_distinguish_signed_cuts_of_the_same_shot(self):
        from sweep_coverage import HERE, locate_review, read
        from tempfile import TemporaryDirectory

        for shot, reel in [("21", "jump"), ("20", "fives"), ("22", "sprint"), ("03", "welcome")]:
            clip = HERE / ("kanpai-sweep-" + reel + ".mp4")
            self.assertEqual(
                locate_review(HERE, shot, read(clip.with_suffix(".json"))["sha256"]), clip
            )
        with TemporaryDirectory() as root:
            for suffix, sha in [("a", "old"), ("b", "new")]:
                clip = Path(root) / ("kanpai-sweep-" + suffix + ".mp4")
                clip.write_bytes(b"cut")
                clip.with_suffix(".json").write_text(
                    json.dumps(dict(sha256=sha, retakes={"21": {}}))
                )
            self.assertEqual(locate_review(Path(root), "21", "new"), clip)
            for shot, sha in [("21", "other"), ("20", "old")]:
                with self.assertRaises(ValueError):
                    locate_review(Path(root), shot, sha)
            other = Path(root) / "kanpai-sweep-duplicate.mp4"
            other.write_bytes(clip.read_bytes())
            other.with_suffix(".json").write_text(clip.with_suffix(".json").read_text())
            with self.assertRaises(ValueError):
                locate_review(Path(root), "21", "new")

    def test_read_the_shirt_separately_from_the_sleeve_and_skin(self):
        from sweep_readability import JACKET_TICKS, JACKET_ZONE, jacket_check

        def materials(shirt=0):
            return {
                "Set sleeve.R": 25,
                "Coat forepart.R | Senior": 574 - shirt,
                "Shirt front.R | Senior": shirt,
                "Background": 1507,
            }

        frames = [dict(frame=i, fitting=materials(106), final=materials()) for i in JACKET_TICKS]
        receipt = dict(actor="Senior", rect=JACKET_ZONE, frames=frames)
        jacket_check(receipt)
        for bad in (materials(1), {**materials(), "Background": 0}, {"Background": 2106}):
            frames[1]["final"] = bad
            with self.assertRaises(ValueError):
                jacket_check(receipt)
        with self.assertRaises(ValueError):
            jacket_check({**receipt, "frames": frames[:1]})

    def test_use_the_latest_material_map_after_titles(self):
        from copy import deepcopy
        from sweep_readability import check_contrast

        folder = Path(__file__).parent
        report = json.loads((folder / "kanpai-sweep-pairs-contrast.json").read_bytes())
        receipt = json.loads((folder / "kanpai-sweep-pairs.json").read_bytes())
        check_contrast(report)
        self.assertEqual(report["encoded"]["sha256"], receipt["sha256"])
        self.assertIn(
            report["camera"]["sha256"],
            [part["sha256"] for part in receipt["retakes"]["20"]["sources"]],
        )
        for change in (
            lambda r: r["encoded"]["board"].update(points=1),
            lambda r: r["camera"]["cuff"].update(luma=127.5),
            lambda r: r["encoded"].update(absolute_luma_gap=5.0),
            lambda r: r["camera"].update(board_tint="f5eedf"),
            lambda r: r["rows"].pop(),
        ):
            bad = deepcopy(report)
            change(bad)
            with self.assertRaises(ValueError):
                check_contrast(bad)

    def test_wall_and_sleeve_stay_separate_for_the_whole_take(self):
        self.assertEqual(render.board_finish("20"), "98b7ca")
        self.assertIsNone(render.board_finish("17"))
        with self.assertRaises(ValueError):
            render.board_finish("17", True)
        args = SimpleNamespace(
            shot="20",
            threshold=0.157,
            minimum=2,
            samples=4,
            first_fitting=False,
            subdivision=None,
            bounces=4,
            ivory_board=False,
        )
        import sweep_lining

        config = dict(
            minimum=2,
            first_fitting=False,
            subdivision=None,
            limit=4,
            elbow_backing=sweep_lining.REVISION,
        )
        receipt = dict(frames=[dict(threshold=0.157, config=config)])
        import sweep_spacing

        with self.assertRaisesRegex(ValueError, "neighbour spacing"):
            render.resumed(receipt, args)
        config["spacing"] = sweep_spacing.settings("20")
        import sweep_notices

        with self.assertRaisesRegex(ValueError, "hand clearance"):
            render.resumed(receipt, args)
        config["notices"] = sweep_notices.profile()
        import sweep_rally

        with self.assertRaisesRegex(ValueError, "ponytail"):
            render.resumed(receipt, args)
        config["rally"] = sweep_rally.profile()
        with self.assertRaises(ValueError):
            render.resumed(receipt, args)
        args.ivory_board = True
        render.resumed(receipt, args)
        config["board"] = render.WALL_BOARD
        with self.assertRaises(ValueError):
            render.resumed(receipt, args)
        args.ivory_board = False
        render.resumed(receipt, args)
        config.pop("elbow_backing")
        with self.assertRaisesRegex(ValueError, "lining"):
            render.resumed(receipt, args)

    def test_partition(self):
        for k, count in LENGTH.items():
            for size in (1, 21, 24, 30, 320):
                parts = render.plans(k, 1, count, size)
                self.assertTrue(all(0 < hi - lo + 1 <= size for lo, hi in parts))
                self.assertEqual(
                    [i for a, b in parts for i in range(a, b + 1)], list(range(1, count + 1))
                )
        self.assertEqual(render.plans("21", 23, 225, 24)[0][0], 23)

    def test_pickups_are_native_whole_frames(self):
        self.assertEqual(
            render.retakes("21", [46, 42, 47, 48, 70], 2), [(42, 42), (46, 47), (48, 48), (70, 70)]
        )
        for bad in ((0,), (226,), (45, 45), ()):
            with self.assertRaises(ValueError):
                render.retakes("21", bad, 24)

    def test_projection_maps_and_mesh_reports(self):
        from sweep_edit import table_summary, lens_summary

        risk = [".R", 2, [[105, 291], [108, 293]]]
        rows = [
            dict(index=6, clearances={"Lead": {}}, sleeve_rays={"Lead": [risk]}, hems={"Lead": []}),
            dict(
                index=7,
                clearances={"Lead": {"mm": 7.3, "nearest": "Coat"}},
                sleeve_rays={"Lead": []},
                hems={"Lead": [[".L", "outer", 8]]},
            ),
            dict(index=8, clearances={"Lead": {"mm": 3.1, "nearest": "Shirt"}}),
        ]
        self.assertEqual(
            table_summary(rows)["Lead"], dict(checked=3, touch=[], mm=3.1, nearest="Shirt", frame=8)
        )
        self.assertEqual(lens_summary(rows)["Lead"], dict(checked=2, review=[[6, [risk]]]))
        self.assertEqual(
            lens_summary(rows, "hems")["Lead"], dict(checked=2, review=[[7, [[".L", "outer", 8]]]])
        )

    def test_review_card_uses_the_same_clock_and_no_chapter_track(self):
        import tempfile
        from unittest.mock import patch
        import sweep_compare as compare

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            compare, "run"
        ) as encode, patch.object(compare, "video_check") as validate:
            wd = Path(tmp)
            for row in compare.CAST:
                start = compare.BOUNDS["21"][0]
                item = compare.card(wd, "previous", "jump", row, start, "out.mp4")
                cmd = encode.call_args.args[0]
                seeks = [
                    round(float(cmd[i + 1]) * compare.FPS) for i, v in enumerate(cmd) if v == "-ss"
                ]
                self.assertEqual(seeks, [item["source"], row[1] - 1])
                self.assertEqual(item["count"], 52)
                clocks = [
                    ln
                    for ln in (wd / "card.ass").read_text().splitlines()
                    if ln.startswith("Dialogue:") and ",Right," in ln
                ]
                self.assertEqual(len(clocks), 52)
                for i, line in enumerate(clocks):
                    self.assertIn(f"第 {i+row[1]:03d} 格", line)
                    self.assertTrue(line.endswith(compare.clock(item["source"] + i)))
                    self.assertIn(f",0:{compare.clock(i)},0:{compare.clock(i+1)},", line)
                self.assertEqual(cmd[cmd.index("-map_chapters") + 1], "-1")
                self.assertEqual(cmd[cmd.index("-fps_mode") + 1], "cfr")
                self.assertEqual(cmd[cmd.index("-r") + 1], "25")
                validate.assert_called_with("out.mp4", 52)
                width, height, left, top = item["crop"]
                self.assertTrue(0 <= left <= 1280 - width and 0 <= top <= 720 - height)

    def test_compare_without_lyrics_excludes_old_replacements(self):
        import sweep_compare as compare
        from unittest.mock import patch

        reference = Path(__file__).with_name("kanpai-performance-source.json")
        digest = json.loads(reference.read_bytes())["sha256"]
        with patch.object(compare, "digest", return_value=digest):
            self.assertEqual(compare.clean_reference(reference, audit.SHOTS), reference)
            for shot in ("23", "28d", "30a"):
                with self.assertRaises(ValueError):
                    compare.clean_reference(reference, [shot])
        with patch.object(compare, "digest", return_value="old"):
            with self.assertRaises(ValueError):
                compare.clean_reference(reference, ["27"])
        # The reverse angles in shot 27 postdate the original Quest cut.
        rows = compare.BEFORE + compare.CAST + compare.AFTER
        self.assertEqual({r[0] for r in rows}, set(audit.SHOTS))
        for k, lo, hi, x, y, size, *_ in rows:
            self.assertTrue(1 <= lo <= hi <= LENGTH[k])
            compare.crop(x, y, size)

    def test_final_jpeg_scale_preserves_defaults_and_rejects_invalid_values(self):
        from sweep_proof import jpeg_scale

        self.assertEqual([jpeg_scale(None), jpeg_scale(None, True)], [1, 2])
        for n in (1, 3, 31):
            self.assertEqual(jpeg_scale(n, True), n)
        for n in (0, -1, 32, 3.1, "4", True):
            with self.assertRaises(ValueError):
                jpeg_scale(n)

    def test_six_people_share_the_airborne_frame_and_fitting(self):
        from sweep_proof import lineup
        from sweep_gesture import REVISION
        from sweep_compare import CAST

        rows = [dict(index=i) for i in range(1, LENGTH["21"] + 1)]
        with self.assertRaisesRegex(ValueError, "revised airborne"):
            lineup("21", "clean", rows)
        rows[55]["config"] = dict(free_hand=REVISION, lantern_load=True, raised_pad=True)
        plates = lineup("21", "clean", rows)
        self.assertEqual([p[0] for p in plates], [56] * 6)
        self.assertEqual([p[1:] for p in plates], [r[3:] for r in CAST])
        for k, ref in [("27", "clean"), ("21", None)]:
            with self.assertRaisesRegex(ValueError, "--clean-base"):
                lineup(k, ref, rows)
        rows[55]["config"]["lantern_load"] = False
        with self.assertRaisesRegex(ValueError, "revised airborne"):
            lineup("21", "clean", rows)

    def test_platform_proof_requires_uncaptioned_reference(self):
        import sweep_compare as compare
        import sweep_proof as proof
        from unittest.mock import patch

        rows = proof.FRAMES["22"]
        self.assertEqual([r[0] for r in rows], [41, 43, 45, 48])
        for _, x, y, size, *_ in rows:
            width, height, left, top = compare.crop(x, y, size)
            self.assertTrue(left <= 360 < 602 < left + width)
            self.assertTrue(top <= 525 < 680 < top + height)
        with patch.object(proof, "digest", return_value=proof.SOURCE):
            with self.assertRaisesRegex(ValueError, "clean-base"):
                proof.make(None, Path("not-a-published-test-picture.jpg"), "22")

    def test_toast_stills_show_the_return_after_contact(self):
        import sweep_compare as compare
        import sweep_proof as proof
        from unittest.mock import patch

        for shot in ("11", "19", "28a"):
            rows = proof.FRAMES[shot]
            self.assertTrue(any(item[0] < 62 for item in rows))
            self.assertTrue(any(item[0] > 84 for item in rows))
            for frame, x, y, size, *_ in rows:
                self.assertTrue(1 <= frame <= compare.LENGTH[shot])
                w, h, l, t = compare.crop(x, y, size)
                self.assertTrue(l <= x < l + w and t <= y < t + h)
            with patch.object(proof, "digest", return_value=proof.SOURCE):
                with self.assertRaisesRegex(ValueError, "clean-base"):
                    proof.make(None, Path("not-a-published-test-picture.jpg"), shot)

    def test_cake_first_print_clock(self):
        import sweep_compare as compare
        import sweep_proof as proof
        import tempfile
        from unittest.mock import patch

        x = next(row for row in proof.FRAMES["10"] if row[0] == 68)
        self.assertEqual(x[0], 68)
        row = ("10", x[0], *x)
        with tempfile.TemporaryDirectory() as tmp, patch.object(compare, "run") as encode:
            wd = Path(tmp)
            offset = compare.BOUNDS["10"][0]
            compare.card(wd, "early", "new", row, offset, "new.jpg", still=True, fitting=True)
            cmd = encode.call_args.args[0]
            seeks = [cmd[i + 1] for i, v in enumerate(cmd) if v == "-ss"]
            self.assertEqual(seeks, ["2.680", "2.680"])
            self.assertIn("本輪初拍", (wd / "card.ass").read_text())
            with self.assertRaises(ValueError):
                compare.card(wd, "early", "new", row, 0, "new.jpg", still=True, fitting=True)

    def test_continuous_review_locates_each_shot_and_rejects_skips(self):
        import sweep_edit as edit

        receipt = dict(
            takes=["02", "03"],
            retakes={"02": {}, "03": {}},
            languages=["ja", "zh-Hant"],
            dimensions=[1280, 720],
            fps=25,
            frames=248,
        )
        self.assertEqual(edit.review_offset("02", receipt), 0)
        self.assertEqual(edit.review_offset("03", receipt), 146)
        for seq in (["03", "02"], ["02", "04"], ["02", "02"], ["02", "missing"]):
            wrong = dict(
                receipt,
                takes=seq,
                retakes=dict.fromkeys(seq),
                frames=sum(LENGTH.get(k, 0) for k in seq),
            )
            with self.assertRaises(ValueError):
                edit.review_offset("02", wrong)
        with self.assertRaises(ValueError):
            edit.review_offset("03", dict(receipt, frames=249))

    def test_cutaway_and_toast_compilations_require_both_timelines(self):
        import sweep_edit as edit

        for shots in (["06", "17", "18"], ["11", "28a"]):
            starts = {k: dict(start=edit.BOUNDS[k][0], count=LENGTH[k]) for k in shots}
            log = dict(
                takes=shots,
                retakes=starts,
                languages=["ja", "zh-Hant"],
                dimensions=[1280, 720],
                fps=25,
                frames=sum(LENGTH[k] for k in shots),
                picture_spans=edit.review_spans(shots),
            )
            for i, shot in enumerate(shots):
                self.assertEqual(edit.review_offset(shot, log), sum(LENGTH[k] for k in shots[:i]))
            for key in ("review", "song"):
                span = log["picture_spans"][1][key]
                span[0] += 1
                with self.assertRaisesRegex(ValueError, "edit points"):
                    edit.review_offset(shots[0], log)
                span[0] -= 1
            starts[shots[-1]]["count"] -= 1
            with self.assertRaisesRegex(ValueError, "edit points"):
                edit.review_offset(shots[0], log)
            with self.assertRaises(ValueError):
                edit.review_spans(shots[::-1])

    def test_approved_excerpt_rejects_a_different_source(self):
        import sweep_edit as edit
        from unittest.mock import patch

        reference = edit.HERE / "kanpai-sweep-jump.mp4"
        with patch.object(
            edit,
            "digest",
            return_value=json.loads(reference.with_suffix(".json").read_bytes())["sha256"],
        ), patch.object(edit, "copy_range") as copy:
            with self.assertRaisesRegex(ValueError, "stale"):
                edit.match_review("21", reference, [], "stale.mp4")
            copy.assert_not_called()

    def test_reviewed_shot_must_be_present_once_and_use_its_own_pickups(self):
        import sweep_edit as edit
        from unittest.mock import patch

        reference = edit.HERE / "kanpai-sweep-fives.mp4"
        receipt = json.loads(reference.with_suffix(".json").read_bytes())
        parts = receipt["retakes"]["20"]["sources"]
        self.assertTrue(any(p.get("pickup") for p in parts))
        with patch.object(edit, "digest", return_value=receipt["sha256"]):
            self.assertEqual(edit.reviewed("20", reference, parts), receipt["sha256"])
            with self.assertRaisesRegex(ValueError, "standalone"):
                edit.reviewed("21", reference, parts)
            with self.assertRaisesRegex(ValueError, "stale"):
                edit.reviewed("20", reference, [p for p in parts if not p.get("pickup")])
        with self.assertRaisesRegex(ValueError, "repeated"):
            edit.review_paths(["20"], matches=[("20", reference), ("20", reference)])
        with self.assertRaisesRegex(ValueError, "Unknown"):
            edit.review_paths(["21"], matches=[("20", reference)])

    def test_movie_requires_the_actual_new_frames(self):
        from sweep_coverage import BOUNDS, compare, TOTAL

        previous = list(range(TOTAL))
        film = list(previous)
        lo, hi = BOUNDS["21"]
        jump = [x + TOTAL for x in range(lo, hi)]
        film[lo:hi] = jump
        shots = {"21": [lo, hi]}
        observed = compare(previous, film, shots, ["21"], {"21": jump})
        self.assertEqual(observed["21"], 225)
        self.assertEqual(sum(observed.values()), 225)
        for required, reference in [(["21", "02"], jump), (["21"], jump[::-1])]:
            with self.assertRaises(ValueError):
                compare(previous, film, shots, required, {"21": reference})
        for index in (lo - 1, lo, hi - 1, hi):
            mismatch = list(film)
            mismatch[index] = previous[index] if lo <= index < hi else -1
            with self.assertRaises(ValueError):
                compare(previous, mismatch, shots, ["21"])

        left = BOUNDS["20"][0]
        earlier = [x + TOTAL for x in range(left, lo)]
        film[left:lo] = earlier
        shots["20"] = [left, lo]
        self.assertEqual(
            sum(compare(previous, film, shots, ["20", "21"], {"20": earlier, "21": jump}).values()),
            349,
        )
        film[lo - 1] += 1
        with self.assertRaisesRegex(ValueError, "excerpt differs"):
            compare(previous, film, shots, ["21"], {"20": earlier, "21": jump})

    def test_missing_checks_are_not_clean_checks(self):
        from sweep_coverage import observations

        role = {"Lead": {"feet": {}}}
        shown = dict(tables={}, hems={}, sleeves={"Lead": dict(checked=146, review=[])})
        total, messages = observations("02", shown, role)
        self.assertEqual(total["sleeves"], 146)
        self.assertEqual(len(messages), 1)
        shown["hems"] = {"Lead": dict(checked=146, review=[])}
        self.assertEqual(observations("02", shown, role)[1], [])
        shown["hems"]["Lead"]["review"] = [[125, [[".R", "outer", 1]]]]
        self.assertIn("125", observations("02", shown, role)[1][0])

    def test_21_delivery_records(self):
        from sweep_coverage import observations, read, check_take, HERE

        rig = read(HERE / "kanpai-sweep-rig.json")
        take = read(HERE / "kanpai-sweep-jump.json")["retakes"]["21"]
        check_take("21", take, take["sha256"])
        counts, messages = observations("21", take, rig["21"]["actors"])
        self.assertEqual(counts, dict(tables=1350, sleeves=1350, hems=0))
        self.assertEqual(messages, [])

    def test_fittings(self):
        from sweep_edit import settings

        row = dict(shot="21", spp=8, threshold=0.107)
        self.assertTrue(settings(row)["first_fitting"])
        with self.assertRaises(ValueError):
            settings(dict(row, shot="11"))
        row["config"] = dict(first_fitting=False)
        self.assertFalse(settings(row)["first_fitting"])

    def test_which_shoes(self):
        self.assertEqual(stage.walkers("18"), ("Junior",))
        self.assertEqual(stage.walkers("17"), ("Lead",))
        self.assertEqual(stage.walkers("30b"), ("Lead",))
        self.assertEqual(stage.walkers("21"), ())

    def test_coverage(self):
        covered = set(audit.SHOTS) | audit.PRIOR | audit.EXTERIORS
        self.assertEqual(set(LENGTH), covered)
        self.assertFalse(set(audit.SHOTS) & audit.PRIOR)
        self.assertIn("21", audit.SHOTS)
        self.assertIn("20", audit.SHOTS)
        self.assertEqual(audit.PRIOR, {"23", "28d", "30a"})
        self.assertEqual(len(table.PUB), 12)
        self.assertFalse(table.PUB & table.BARS.keys())

    def test_x264_defaults_resume_and_reject_non_finite_rates(self):
        self.assertEqual(render.print_crf("21"), 14)
        self.assertEqual(render.print_crf("16"), 16.4)
        self.assertEqual(render.print_crf("21", "19.75"), 19.75)
        for bad in ("nan", "inf", "-1", "0", 52):
            with self.assertRaises(ValueError):
                render.compression(bad)
        args = SimpleNamespace(
            shot="06",
            samples=3,
            threshold=0.18,
            minimum=2,
            first_fitting=False,
            subdivision=None,
            bounces=3,
            crf=None,
        )
        config = dict(minimum=2, first_fitting=False, subdivision=None, limit=3)
        info = dict(frames=[dict(threshold=0.18, config=config)])
        render.resumed(info, args)
        args.crf = 16.4
        render.resumed(info, args)
        args.crf = 18.5
        with self.assertRaisesRegex(ValueError, "CRF"):
            render.resumed(info, args)
        config["print_crf"] = 18.5
        render.resumed(info, args)

    def test_changed_settings_cannot_resume(self):
        args = SimpleNamespace(
            shot="21",
            first_fitting=True,
            minimum=4,
            samples=8,
            threshold=0.107,
            bounces=None,
            subdivision=None,
        )
        rows = {"frames": [{"threshold": 0.107}]}
        render.resumed(rows, args)
        args.first_fitting = False
        with self.assertRaises(ValueError):
            render.resumed(rows, args)
        rows["frames"][0]["config"] = dict(
            minimum=4, first_fitting=False, subdivision=None, limit=None
        )
        render.resumed(rows, args)
        args.bounces = 4
        with self.assertRaises(ValueError):
            render.resumed(rows, args)

    def test_lift_rail_holds_insert(self):
        def original(i, u, hero):
            return 1, (1.0, 2.0, 3.0), hero, 50.0, 5.2, hero

        cam = stage.lift_rail(original)
        for i in range(98, 143):
            self.assertEqual(cam(i, 0, "pose"), original(i, 0, "pose"))
        self.assertGreater(cam(58, 0.2, "pose")[1][2], 3.6)
        self.assertGreater(cam(170, 0.8, "pose")[1][2], 3.4)


class Release(unittest.TestCase):
    def setUp(self):
        from sweep_coverage import read, HERE, signoff

        self.rig, self.feet, self.sleeves, self.shirts = [
            read(HERE / ("kanpai-sweep-" + label + ".json"))
            for label in ("rig", "feet", "fittings", "shirts")
        ]
        self.takes = {
            k: {
                "sleeves": {
                    who: {"checked": 61 if (k, who) == ("10", "Host") else LENGTH[k]}
                    for who in entry["actors"]
                }
            }
            for k, entry in self.rig.items()
        }
        self.check = signoff

    def verify(self, warnings=()):
        return self.check(self.rig, self.feet, self.sleeves, self.shirts, self.takes, warnings)

    def test_carried_props_move_with_the_hands(self):
        held = {
            (k, who): actor["world_prop_drift_mm"]
            for k, shot in self.rig.items()
            for who, actor in shot["actors"].items()
            if "world_prop_drift_mm" in actor
        }
        self.assertEqual(set(held), set(audit.WORLD_PROPS))
        for pair, props in held.items():
            self.assertEqual(set(props), set(audit.WORLD_PROPS[pair]))
            for readings in props.values():
                self.assertEqual(set(readings), set(gait.SIDES))
                self.assertLessEqual(max(readings.values()), 0.001)

    def test_local_hand_path_detects_one_slipping_digit(self):
        ticks = 5
        base = np.repeat(np.eye(4)[None], ticks, axis=0)
        pose = SimpleNamespace(
            shot="06",
            who="Lead",
            F=ticks,
            stack=base.copy(),
            world=base.copy(),
            at=lambda name, end=0: np.zeros((ticks, 3)),
        )
        start = audit.hand_paths(pose)
        pose.stack[:, 1, 3] = pose.world[:, 1, 3] = np.linspace(0, 0.26, ticks)
        finish = audit.hand_paths(pose)
        self.assertEqual(audit.motion_error(start, finish), {"stack": {".L": 0.0, ".R": 0.0}})
        finish["stack", ".L"][3, 14, 1] += 0.002
        with self.assertRaisesRegex(ValueError, "Relative hand motion"):
            audit.motion_error(start, finish)
        pose.stack[3, 1, 3] -= 0.02
        with self.assertRaisesRegex(ValueError, "Relative hand motion"):
            audit.motion_error(start, audit.hand_paths(pose))

    def test_feet_summary_is_reproducible(self):
        from sweep_steps import ledger

        self.assertEqual(self.feet, ledger(self.feet["original"], self.feet["updated"]))
        with self.assertRaises(ValueError):
            ledger(self.feet["updated"], self.feet["original"])

    def test_first_desk_shots_keep_full_surface_checks(self):
        from sweep_coverage import read, HERE

        entries = read(HERE / "kanpai-sweep-tables.json")
        want = set()
        for k, label in (("03", "welcome"), ("10", "cake")):
            cut = read(HERE / f"kanpai-sweep-{label}.json")["retakes"][k]["tables"]
            for who in self.rig[k]["actors"]:
                if (k, who) == ("10", "Host"):
                    continue  # The travelling tray has a separate 61-frame test.
                identifier = f"{k}-{who}"
                want.add(identifier)
                item = entries[identifier]
                self.assertEqual((item["shot"], item["actor"], item["frames"]), (k, who, LENGTH[k]))
                self.assertEqual(item["ticks"], list(range(1, LENGTH[k] + 1)))
                self.assertEqual(item["through_table"], {})
                near = []
                for name, part in item["table"].items():
                    self.assertEqual(part["overlaps"], [])
                    if part["zone"]:
                        near.append((part["closest_mm"], part["near_tick"], name))
                actual = cut[who]
                self.assertEqual(actual["checked"], LENGTH[k])
                self.assertEqual(actual["touch"], [])
                if near:
                    self.assertEqual(min(near), (actual["mm"], actual["frame"], actual["nearest"]))
                else:
                    self.assertNotIn("mm", actual)
        self.assertEqual(set(entries), want)

    def test_reject_incomplete_or_stale_cuff_measurements(self):
        from sweep_wrist import compare
        from sweep_coverage import read, HERE

        data = read(HERE / "kanpai-sweep-wrist.json")
        a, b = data["initial"], data["revised"]
        self.assertEqual(data, json.loads(json.dumps(compare(a, b))))
        b["07"]["frames"] -= 1
        with self.assertRaisesRegex(ValueError, "every cuff"):
            compare(a, b)
        b["07"]["frames"] += 1
        b["17"]["intersects"] = [[74, {"edge/arm": 3}]]
        with self.assertRaisesRegex(ValueError, "Inspect"):
            compare(a, b)

    def test_thumb_watch_and_free_hand_require_independent_samples(self):
        from sweep_coverage import HERE, read, handoff

        roll = read(HERE / "kanpai-sweep-roll.json")
        pinch = read(HERE / "kanpai-sweep-pinch.json")
        self.assertIn("350 格", handoff(pinch, roll))
        for row, field, bad in (
            (roll["17"], "thumb_gap_upper_mm", {}),
            (roll["17"], "left_hand_against", ["Coat forepart"]),
            (roll["12"], "obstacles", ["Lapis dial"]),
            (roll["28b"], "max_seam_spread_mm", 2.51),
            (pinch["07"]["revised"], "intersections", [[1, "Arm.R", 3]]),
            (pinch["17"]["revised"], "little_finger_in_palm_deg", {}),
        ):
            old = row[field]
            row[field] = bad
            with self.assertRaises(ValueError):
                handoff(pinch, roll)
            row[field] = old

    def test_fitting_files_cover_the_film(self):
        self.assertIn("99,968", self.verify())
        self.assertEqual(self.sleeves["performances"], 83)
        with self.assertRaises(ValueError):
            self.verify(["unresolved camera sample"])
        self.takes.pop("02")
        with self.assertRaises(ValueError):
            self.verify()

    def test_finger_contact_is_checked_up_to_the_change_of_prop(self):
        for shot, key in (("07", "card"), ("17", "badge")):
            record = self.rig[shot]["actors"]["Lead"][key]
            record["index_tip_constrained"] = False
            with self.assertRaisesRegex(ValueError, "index fingertip"):
                self.verify()
            record["index_tip_constrained"] = True
        record["checked_through"] -= 1
        with self.assertRaisesRegex(ValueError, "release time"):
            self.verify()

    def test_strict_readback_uses_the_report_directory_after_counting_lap_pairs(self):
        """Simulate the mux only. Use the published cast, shirt, shoe and sleeve files."""
        from unittest.mock import patch
        import sweep_coverage as coverage
        from sweep_lap import MEASURED
        from sweep_roll import PULL_MM
        from sweep_wrist import REVISION

        movie = Path("test-feature.mp4")
        master = coverage.read(coverage.BASE.with_suffix(".json"))
        previous = [0] * coverage.TOTAL
        shots = {k: coverage.BOUNDS[k] for k in self.takes}
        edited = [int(k in shots) for k in coverage.IDS for _ in range(LENGTH[k])]
        hashes = {k: "insert" + k for k in self.takes}
        for k, take in self.takes.items():
            n = LENGTH[k]
            take.update(
                shot=k,
                start=shots[k][0],
                count=n,
                device="cpu",
                geometry=[1280, 720],
                fps=25,
                sha256=hashes[k],
                first_fitting_ticks=[],
                lines={"all_frames": n},
                sources=[{"lo": 1, "hi": n}],
                settings=[dict(cuff_pull_mm=PULL_MM.get(k), right_shirt=REVISION)],
                tables={},
                hems={},
            )
            import sweep_lining

            if k == "13":
                proof = coverage.read(coverage.HERE / "kanpai-sweep-handle.json")
                take["sources"][0]["sha256"] = proof["print_sha256"]
            if k in ("07", "17"):
                import sweep_office

                take["office_ticks"] = list(range(1, n + 1))
                take["settings"][0]["right_jacket"] = sweep_office.REVISION
                import sweep_stationery

                take["settings"][0]["stationery"] = sweep_stationery.profile(k)
                take["stock"] = coverage.read(coverage.HERE / "kanpai-sweep-stock.json")[k]
            if k == "19":
                import sweep_wave

                take["wave_ticks"] = list(range(1, n + 1))
                take["settings"][0]["wave"] = sweep_wave.REVISION
            import sweep_pair_cuffs
            import sweep_waiting, sweep_prop_grip

            take["settings"][0].update(sweep_prop_grip.settings(k))
            if k == "15":
                import sweep_clinic

                take["settings"][0]["reaction"] = sweep_clinic.settings()
            if k in ("04", "15"):
                import sweep_pocket

                take["settings"][0]["pockets"] = sweep_pocket.REVISION
            if k == "04":
                import sweep_desk, sweep_keys

                take["settings"][0].update(
                    desk_release=sweep_desk.REVISION, keycaps=sweep_keys.REVISION
                )
                sample = coverage.read(coverage.HERE / "kanpai-sweep-desk.json")
                take["keyboard_mm"] = sample["final"]["keyboard_mm"]

            if k in sweep_pair_cuffs.CAST:
                take["settings"][0]["paired_cuffs"] = sweep_pair_cuffs.REVISION
                if sweep_pair_cuffs.has_watch(k):
                    import sweep_watchseat

                    take["settings"][0]["watch_seat"] = sweep_watchseat.REVISION
            if k == "21":
                import sweep_gesture

                take["settings"][0].update(
                    free_hand=sweep_gesture.REVISION, raised_pad=True, lantern_load=True
                )
            if k == "27":
                take["reverse_ticks"] = list(range(41, 109))
                take["applause_pad_ticks"] = [
                    *range(95, 108),
                    *range(210, 223),
                    *range(253, 291),
                ]
            if k == "29a":
                take["settings"][0]["first_clap_mm"] = 7.0
            if k in ("26", "27"):
                take["settings"][0]["tucked_for_clap"] = True
            if k == "26":
                take["settings"][0]["waiting"] = sweep_waiting.REVISION
            if k in sweep_lining.CUTS:
                take["lining_ticks"] = list(range(1, n + 1))
                take["settings"][0]["elbow_backing"] = sweep_lining.REVISION
            if k in ("11", "12", "13", "24", "28a", "28b"):
                import sweep_barrel

                take["barrel_ticks"] = list(
                    range(1, n + 1) if k in sweep_barrel.POSES else sweep_barrel.needed(k)
                )
                take["settings"][0]["clink_barrel"] = sweep_barrel.version(k)
            import sweep_listener
            import sweep_spacing, sweep_greeting, sweep_place

            if k == "03":
                take["settings"][0]["greeting"] = sweep_greeting.profile()
            if k in sweep_place.GLASSES:
                take["settings"][0]["setting"] = sweep_place.profile(k)
                take["coaster_frames"] = n
            if k == "20":
                import sweep_notices

                import sweep_rally

                take["settings"][0]["notices"] = sweep_notices.profile()
                take["settings"][0]["rally"] = sweep_rally.profile()
                take["settings"][0]["rally_elbows"] = sweep_rally.GUEST_FOLDS.copy()
            import sweep_axis

            if k in sweep_axis.FITS:
                take["settings"][0]["humerus"] = sweep_axis.profile(k)
                take["upper_arm"] = {}
                records = coverage.read(coverage.HERE / "kanpai-sweep-axis.json")["fits"]
                for who in sweep_axis.FITS[k]:
                    for tag, data in records[k + ":" + who]["arms"].items():
                        fit = data["fitted"]
                        take["upper_arm"][who + tag] = dict(
                            frames=n,
                            rings=fit["rings"],
                            station=fit["station"],
                            peak_mm=fit["max_offset_mm"],
                            tick=fit["frame"],
                        )
            if k in sweep_spacing.REVISED:
                take["settings"][0]["spacing"] = sweep_spacing.settings(k)
            if k == "10":
                import sweep_platter

                take["settings"][0]["platter"] = sweep_platter.profile()
                take["platter_ticks"] = list(range(1, sweep_platter.COUNT + 1))
            if k in sweep_listener.ACTORS:
                take["settings"][0]["listeners"] = sweep_listener.REVISION
            if k == "28b":
                log = coverage.read(Path(__file__).with_name("kanpai-sweep-rig.json"))
                take["settings"][0]["dial_cue"] = log[k]["actors"]["Lead"]["dial_cue"]
            if k in ("11", "28a"):
                frontal = 73 if k == "11" else n
                take["collars"] = {
                    who: dict(checked=frontal, visible=frontal, review=[])
                    for who in ("Junior", "Senior")
                }
            import sweep_collar

            if k == "15":
                import sweep_shirt

                take["settings"][0]["doctor_yoke"] = sweep_shirt.LAB_REVISION
                take["collars"] = dict(Senior=dict(checked=67, visible=67, review=[]))
            if k in sweep_collar.SIDE:
                take["collars"] = dict(
                    Junior=dict(checked=n - (26 if k == "28b" else 0), visible=1, review=[])
                )
            for who, entry in self.rig[k]["actors"].items():
                take["sleeves"][who]["review"] = []
                if "support_surface" in entry:
                    take["tables"][who] = dict(checked=take["sleeves"][who]["checked"], touch=[])
                if "feet" in entry and k not in ("20", "21"):
                    take["hems"][who] = dict(checked=n, review=[])
            if k in MEASURED:
                take["lap"] = dict(actor="Senior", checked=n, panel_pairs=6 * n, touch=[])
        self.takes["22"]["lines"].update(center_x=956, clear_left=704)
        meta = dict(
            master,
            source_sha256=coverage.SOURCE,
            sha256="test",
            retakes=self.takes,
            replaced=shots,
            unmodified_frames=edited.count(0),
            inserts_sha256=hashes,
        )
        chapters = [(k + " title", *coverage.BOUNDS[k]) for k in coverage.IDS]
        read = coverage.read
        files = {movie.with_suffix(".json"): meta}
        load = lambda p: files[p] if p in files else read(p)
        with patch.multiple(
            coverage,
            read=load,
            digest=lambda p: "test" if p == movie else coverage.SOURCE,
            sound=lambda p: meta["soundtrack"],
            check_picture=lambda *args: range(coverage.TOTAL),
            chapter_list=lambda _: chapters,
            frame_hashes=lambda p: edited if p == movie else previous,
            reviewed=lambda *args: None,
            review_frames=lambda k, p: edited[slice(*shots[k])],
        ):
            result = coverage.report(movie, shots, strict=True)
            take = self.takes["27"]["upper_arm"]["Lead.L"]
            take["peak_mm"] += 2
            with self.assertRaisesRegex(ValueError, "photographed and measured arms"):
                coverage.report(movie, shots, strict=True)
        self.assertIn("1,554 個角色影格", result)
        self.assertIn("99,968", result)
        self.assertIn("380 個角色影格", result)
        self.assertIn("33,075", result)
        self.assertIn("86,625", result)
        self.assertIn("3,223", result)
        self.assertIn(f"{sum(6*LENGTH[k] for k in MEASURED):,} 對面料", result)

    def test_section_rays_do_not_replace_the_lantern_surface_test(self):
        self.sleeves["shots"]["21"]["Bob"]["upper_left_layers"] -= 1
        with self.assertRaisesRegex(ValueError, "left lantern sleeve"):
            self.verify()

    def test_each_side_and_each_guest_are_required(self):
        self.shirts["shots"]["11"]["sides"][".R"]["review"] = [[86, 1]]
        with self.assertRaisesRegex(ValueError, "inside shirt"):
            self.verify()
        self.shirts["shots"]["11"]["sides"][".R"]["review"] = []
        self.sleeves["shots"]["21"].pop("Pony")
        with self.assertRaisesRegex(ValueError, "sleeve fitting"):
            self.verify()

    def test_footwork_is_checked_on_the_output_clock(self):
        self.feet["updated"]["30b"]["actors"]["Lead"]["frames"] = 150
        with self.assertRaisesRegex(ValueError, "playback"):
            self.verify()
        self.feet["updated"]["30b"]["actors"]["Lead"]["frames"] = 145
        self.feet["updated"]["17"]["actors"]["Lead"]["sides"][".L"].pop("roll")
        with self.assertRaisesRegex(ValueError, "heel"):
            self.verify()

    def test_collected_checks_cannot_hide_a_missed_actor(self):
        self.takes["10"]["sleeves"]["Host"]["checked"] = 60
        with self.assertRaisesRegex(ValueError, "coverage"):
            self.verify()
        self.takes["10"]["sleeves"]["Host"]["checked"] = 61
        self.sleeves["counts"]["inward_rays"] = 1
        with self.assertRaisesRegex(ValueError, "totals"):
            self.verify()


class Soles(unittest.TestCase):
    def test_station_and_doorway(self):
        r = np.eye(3)[None]
        a = np.zeros((1, 3))
        p = np.array([[0.0, 0.0, -0.033], [0.04, 0.077, -0.028]])
        with self.subTest("platform edge"):
            t = SimpleNamespace(shot="22")
            np.testing.assert_allclose(gait.floor(t, a, r, p), [0.0337])
            np.testing.assert_allclose(gait.pivots(t, a, r, p), p[1:])
        with self.subTest("curb"):
            t = SimpleNamespace(shot="02")
            a[:, 0] = 2.1
            np.testing.assert_allclose(gait.floor(t, a, r, p), [0.1335])
            np.testing.assert_allclose(gait.pivots(t, a, r, p), p[1:])

    def test_contact_is_at_the_real_height(self):
        t = SimpleNamespace(shot="22")
        p = np.array([[0, 0, -0.03], [0.005, 0.075, -0.028]])
        r = xr(np.deg2rad(np.linspace(-1.0, 1.0, 12)))
        a = np.column_stack((np.linspace(0.0, 0.03, 12), np.zeros((12, 2))))
        lock = np.array([True] * 5 + [False] * 3 + [True] * 4)
        v = gait.align_set(t, a, r, p, lock)
        q = gait.pivots(t, v, r, p)[:-1]
        displacement = np.diff(v, axis=0) + mul(np.diff(r, axis=0), q)
        np.testing.assert_allclose(displacement[lock[1:] & lock[:-1], :2], 0, atol=1e-12)
        self.assertGreater(np.max(displacement[:, 0]), 0.001)

    def test_snow_shutter(self):
        for strikes, expected in [
            ([24, 49, 74, 98, 123, 148], [24, 148]),
            ([11, 36, 61, 86, 111, 136], [86]),
        ]:
            stance = np.zeros(150, dtype=bool)
            for start in strikes:
                stance[start : start + 12] = True
            self.assertEqual(list(gait.early_landings(stance, 145)), expected)
            self.assertEqual(list(gait.early_landings(stance, 150)), [])

    def test_running_roll(self):
        # The scene starts mid-stride, then comes to a complete stop.
        lock = np.zeros(75, dtype=bool)
        lock[:1] = True
        lock[10:16] = True
        lock[27:32] = True
        lock[44:] = True
        add = gait.run_roll(lock, np.repeat(np.eye(3)[None], len(lock), axis=0))
        self.assertGreater(add[0], 12)
        self.assertLess(add[10], -2)
        self.assertGreater(add[15], 12)
        self.assertGreater(add[17], add[15])
        np.testing.assert_allclose(add[50:], 0, atol=1.0e-10)

    def test_shoe_roll_uses_the_subframe_that_was_drawn(self):
        from sweep_steps import ShoeTrack, roll_report

        local = np.array(
            [[x, y, z] for x in (-0.04, 0.04) for y in (-0.20, 0.05) for z in (-0.114, -0.09)]
        )
        start = np.array([0.14, 0.58, 1.12])
        rotation = xr(0.012)
        first = local @ rotation.T + start
        track = ShoeTrack(first, start, rotation)
        gaps = []
        pitch = []
        for i, deg in enumerate((-8.0, -3.65, 0, 8.2, 13.1)):
            p = local @ xr(np.radians(deg)).T + [1.3, 0.24, 0.2]
            z = p[:, 2] - p[:, 2].min() + (0.01 if i in (0, 4) else 0.0007)
            h, angle = track.sample(p, z)
            gaps.append(h)
            pitch.append(angle)
            self.assertAlmostEqual(deg, angle)
        result = roll_report(np.asarray(gaps), np.asarray(pitch))
        self.assertEqual(
            [(r["frame"], r["phase"]) for r in result["transitions"]],
            [(2, "landing"), (4, "release")],
        )
        self.assertAlmostEqual(result["transitions"][0]["heel_mm"], 0.7)
        self.assertAlmostEqual(result["transitions"][1]["forefoot_mm"], 0.7)
        self.assertLess(track.worst_mm, 0.0001)
        for bad in [p[1:], p * [1, 1, -1], p * [1, 0.96, 1], p[[1, 0, 2, 3, 4, 5, 6, 7]]]:
            with self.assertRaises(ValueError):
                track.sample(bad, bad[:, 2])
        with self.assertRaises(ValueError):
            ShoeTrack(local[local[:, 1] > 0.01], np.zeros(3), np.eye(3))

    def test_release_records_the_mesh_support_on_every_walking_shot(self):
        data = json.loads(Path(__file__).with_name("kanpai-sweep-feet.json").read_bytes())
        for edition in ("original", "updated"):
            for k in gait.WALK:
                actors = data[edition][k]["actors"]
                self.assertEqual(set(actors), set(stage.walkers(k)))
                for stats in actors.values():
                    self.assertEqual(stats["frames"], LENGTH[k])
                    for s in gait.SIDES:
                        report = stats["sides"][s]["roll"]
                        self.assertLess(report["max_rigid_error_mm"], 0.025)
                        for row in report["transitions"]:
                            self.assertIn(row["support"], ("heel", "forefoot", "middle"))
                            self.assertIn(row["phase"], ("release", "landing"))
                            self.assertTrue(1 < row["frame"] < LENGTH[k])
                            self.assertLessEqual(
                                row["minimum_mm"], min(2.0, row["heel_mm"], row["forefoot_mm"])
                            )
        walk = data["updated"]["30b"]["actors"]["Lead"]
        self.assertEqual((walk["keys"], walk["frames"]), (150, 145))
        hit = next(t for t in walk["sides"][".L"]["roll"]["transitions"] if t["frame"] == 49)
        self.assertEqual((hit["phase"], hit["support"]), ("landing", "heel"))
        self.assertGreater(hit["forefoot_mm"], 10)
        import sweep_proof

        self.assertIn(49, [frame[0] for frame in sweep_proof.FRAMES["30b"]])

    def test_platform_roll_on_actual_shoes(self):
        data = json.loads(Path(__file__).with_name("kanpai-sweep-feet.json").read_bytes())
        revised = data["updated"]["22"]["actors"]["Lead"]
        self.assertEqual(revised["air_ticks"], 22)
        for tag, side in revised["sides"].items():
            old = data["original"]["22"]["actors"]["Lead"]["sides"][tag]["roll"]
            roll = side["roll"]
            self.assertLess(roll["max_pitch_step_deg"], old["max_pitch_step_deg"])
            self.assertLess(roll["max_pitch_acceleration_deg_per_frame2"], 6)
            self.assertFalse(side["through_floor"] or side["slide_over_1mm"])
            for row in roll["transitions"]:
                if row["phase"] == "release" and row["frame"] > 1:
                    self.assertLess(row["forefoot_mm"], 2)
                    self.assertGreater(row["heel_mm"], 50)
                elif row["phase"] == "landing" and row["frame"] < 60:
                    self.assertLess(row["heel_mm"], 2)
                    self.assertGreater(row["forefoot_mm"], 15)

    def test_flight(self):
        gaps = np.array([[0, 0, 0, 0, 0.011, 0, 0, 0], [0, 0, 0, 0.011, 0, 0, 0, 0]])
        t = SimpleNamespace(shot="22")
        np.testing.assert_array_equal(gait.bridge_support(t, gaps, np.zeros((32, 2))), gaps < 0.003)
        y = np.array([0.0, 0.0, 0.05, 0.13, 0.08, 0.01, 0.0])
        contact = np.array([1, 1, 0, 0, 0, 1, 1], bool)
        protected = gait.protect(y, contact)
        self.assertTrue(np.all(protected >= y))
        np.testing.assert_array_equal(y[contact], protected[contact])

    def test_air_path_keeps_all_contacts_and_clears_the_threshold(self):
        z = np.r_[np.zeros(6), 0.06, 0.015, 0.135, 0.16, 0.147, 0.1, 0.1, 0.1, 0.1]
        lock = np.r_[np.ones(6), np.zeros(5), np.ones(4)] > 0.5
        floor = np.r_[np.zeros(8), np.full(7, 0.10)]
        fitted = gait.fair_curve(z, 1.95, lock, floor)
        np.testing.assert_array_equal(fitted[lock], z[lock])
        self.assertGreaterEqual(np.min(fitted - floor), -1.0e-9)
        self.assertLess(np.abs(np.diff(fitted, n=2)).max(), np.abs(np.diff(z, n=2)).max())
        with self.assertRaises(ValueError):
            gait.fair_curve(z, 1.95, lock, floor + 0.001)

    def test_knee_reserve_and_heel_contact(self):
        n = 31
        x = np.linspace(0, 1, n)
        center = np.zeros((n, 3))
        center[:, 2] = 0.84 + 0.012 * np.cos(6 * np.pi * x)
        hips = np.stack([center + [0.10, 0, 0], center + [-0.10, 0, 0]])
        shoes = hips.copy()
        shoes[:, :, 2] = 0.064
        # The toe can rise on one side as the other shoe takes the load.
        shoes[0, 7:19, 2] += 0.04 * np.sin(np.linspace(0.18, 2.96, 12))
        ground = np.full((2, n), 0.064)
        legs = np.array([[0.39, 0.40], [0.39, 0.40]])
        pelvis, adjust = gait.settle_knees(center, hips, shoes, ground, legs)
        np.testing.assert_array_equal(adjust[1], 0.0)
        np.testing.assert_array_equal(adjust[0, :7], 0.0)
        height = hips[:, :, 2] + pelvis - shoes[:, :, 2] - adjust
        cosine = (height**2 - (legs**2).sum(1, keepdims=True)) / (2 * legs.prod(1, keepdims=True))
        self.assertLess(cosine.max(), np.cos(np.deg2rad(10.09)))
        self.assertTrue((shoes[:, :, 2] + adjust >= ground - 1.0e-9).all())

    def test_anchored_prop(self):
        eye = np.tile(np.eye(4), (4, 1, 1))
        t = SimpleNamespace(shot="17", world=eye.copy(), badge=eye.copy(), dial=np.zeros((4, 3)))
        gait.translate(t, [0, 0.02, 0.01])
        np.testing.assert_allclose(t.world, t.badge)
        np.testing.assert_allclose(t.dial, t.world[:, :3, 3])


class WorkingSleeve(unittest.TestCase):
    def test_roll_metadata_rejects_a_single_unmoved_sleeve(self):
        from sweep_roll import require_pull

        from sweep_wrist import REVISION

        require_pull("18", [{}])
        with self.assertRaisesRegex(ValueError, "old sleeve"):
            require_pull("07", [{}])
        require_pull("07", [{"right_shirt": REVISION}])
        for shot, mm in (("17", 37.2), ("12", 58.0), ("28b", 58.0)):
            row = {"cuff_pull_mm": mm, "right_shirt": REVISION}
            require_pull(shot, [row, row])
            for cfg in ([], [row, {}], [None], [row, dict(cuff_pull_mm=0.0)]):
                with self.assertRaisesRegex(ValueError, "old sleeve"):
                    require_pull(shot, cfg)

    def test_cuff_allowance_preserves_the_slant_and_the_unequal_sides(self):
        from sweep_wrist import measure_sectors, trim, take_in

        samples = np.full((3, 4, 68), 12.0)
        samples[2, :, [0, 1, 66, 67]] = 3.8
        profile = measure_sectors(samples)
        np.testing.assert_allclose(profile[:, 0], 3.8)
        np.testing.assert_allclose(profile[:, 1:], 12.0)
        amount = trim(profile)
        self.assertEqual(amount.shape, (16, 68))
        self.assertLess(amount[-1, 0], amount[-1, 34])
        self.assertAlmostEqual(amount[-1, 0], amount[-1, -1])
        u = np.linspace(0, np.pi * 2, 68, endpoint=False)[None]
        h = np.linspace(310, 330, 16)[:, None]
        grid = np.zeros((16, 68, 3))
        grid[:, :, 0], grid[:, :, 1], grid[:, :, 2] = (
            25 * np.sin(u),
            29 * np.cos(u),
            h - 3 * np.sin(u),
        )
        new = take_in(grid, np.array([0.0015, -0.0015, -0.0015]), amount)
        np.testing.assert_array_equal(new[:, :, 2], grid[:, :, 2])
        np.testing.assert_allclose(length(new - grid) * 1.5, amount)
        with self.assertRaises(ValueError):
            take_in(grid[:15], np.ones(3), amount)

    def test_only_the_two_free_knuckles_are_exempt_from_the_prop_track(self):
        for shot, prop, end in (("17", "badge", 42), ("07", "card", LENGTH["07"])):
            n = LENGTH[shot]
            base = np.repeat(np.eye(4)[None], n, axis=0)
            coords = {name: np.zeros((n, 3)) for side in gait.SIDES for name in audit.tipkeys(side)}
            take = SimpleNamespace(
                shot=shot,
                who="Lead",
                world=base.copy(),
                F=n,
                at=lambda name, end=0: coords[name],
                **{prop: base.copy()},
            )
            old = audit.hand_paths(take)
            self.assertEqual(old[prop, ".R"].shape, (end, 15, 3))
            self.assertEqual(old[prop, ".L"].shape, (end, 17, 3))
            coords["Finger.2.1.R"][:, 0] += 0.003
            coords["Finger.2.2.R"][:, 0] -= 0.003
            coords["Wrist.R"][end:, 1] += 0.003
            audit.motion_error(old, audit.hand_paths(take))
            for name, i in (("Finger.2.3.R", end - 1), ("Wrist.R", 0), ("Finger.2.1.L", end - 1)):
                coords[name][i, 1] += 0.0001
                with self.assertRaisesRegex(ValueError, "Relative hand motion"):
                    audit.motion_error(old, audit.hand_paths(take))
                coords[name][i, 1] -= 0.0001

    @staticmethod
    def sample():
        import sweep_foldcheck as cuff

        rows = []
        for i in range(1, LENGTH["17"] + 1):
            u = max(0.0, min(1.0, (i - 56) / 9))
            rise = 37.2 * u * u * (3 - 2 * u)
            layers = dict(zip(cuff.SHELL, np.array([12.7, 12.5, 12.6, -2.1, 30.0]) + rise))
            rows.append(dict(tick=i, shift_mm=rise, cuff_mm=layers, contacts=[], pad_mm=0.44))
        return dict(shot="17", rows=rows, against=cuff.OPPOSITE)

    def test_measure_skin_contact_and_seam_alignment_separately(self):
        import sweep_foldcheck as cuff
        from copy import deepcopy

        base = self.sample()
        okay = cuff.summary(base)
        self.assertEqual(len(okay["thumb_gap_upper_mm"]), 10)
        for reason in ("seam", "thumb", "collision", "roll", "ticks", "targets"):
            with self.subTest(reason=reason):
                check = deepcopy(base)
                rows = check["rows"]
                if reason == "seam":
                    rows[66]["cuff_mm"][cuff.SHELL[0]] += 3
                elif reason == "thumb":
                    rows[55]["pad_mm"] = 1.0
                elif reason == "collision":
                    rows[0]["contacts"].append(["Sleeve hem.L", "Arm.R", 1])
                elif reason == "roll":
                    rows[-1]["cuff_mm"][cuff.SHELL[3]] -= 4
                elif reason == "ticks":
                    rows.pop(3)
                else:
                    check["against"] = check["against"][:-1]
                with self.assertRaises(ValueError):
                    cuff.summary(check)

    def test_real_cuff_keys_must_be_additive(self):
        from sweep_foldcheck import SHELL, require_keys

        children = []
        for name in SHELL:
            base = object()
            keys = SimpleNamespace(
                key_blocks={"Gather": SimpleNamespace(relative_key=base)}, reference_key=base
            )
            children.append(
                SimpleNamespace(
                    name=name + " | Lead",
                    type="MESH",
                    hide_render=False,
                    data=SimpleNamespace(shape_keys=keys),
                )
            )
        actor = SimpleNamespace(rig=SimpleNamespace(children=children))
        require_keys(actor)
        children[-1].hide_render = True
        with self.assertRaisesRegex(ValueError, "one sleeve part"):
            require_keys(actor)
        children[-1].hide_render = False
        children[1].data.shape_keys.key_blocks["Gather"].relative_key = object()
        with self.assertRaisesRegex(ValueError, "independent"):
            require_keys(actor)


class CrossSections(unittest.TestCase):
    def test_clink_rejects_a_missing_performance_or_nearest_frame(self):
        import sweep_clink as fit

        with self.assertRaisesRegex(ValueError, "Missing"):
            fit.publish({}, [])
        rows = [dict(tick=i, source_time=round(1 + (i - 1) * 127 / 116, 6)) for i in range(1, 117)]
        item = dict(
            shot="11", actor="Junior", samples=127, frames=116, original_fit=False, results=rows
        )
        fit.check_clock(item, 127)
        rows[58]["source_time"] = 65
        with self.assertRaisesRegex(ValueError, "edit clock"):
            fit.check_clock(item, 127)
        rows.pop()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            fit.check_clock(item, 127)

    def test_release_clink_has_six_actors_at_both_clocks(self):
        import sweep_clink as fit

        report = fit.read(Path(__file__).with_name("kanpai-sweep-clink.json"))
        rigs = fit.read(Path(__file__).with_name("kanpai-sweep-rig.json"))
        count = pairs = rays = 0
        for k in fit.SHOTS:
            self.assertEqual(set(report["shots"][k]), set(fit.CAST))
            for name, row in report["shots"][k].items():
                self.assertEqual(row["frames"], LENGTH[k])
                actor = rigs[k]["actors"][name]
                self.assertEqual(row["keys"], actor["ticks"])
                self.assertEqual(row["hand"], fit.check_hand(name, actor))
                fit.require_fit(row["sections"], LENGTH[k])
                count += LENGTH[k]
                for section in row["sections"].values():
                    for layer in ("outer", "lining"):
                        pairs += section[layer]["paired"]
                        rays += section[layer]["rays"]
        self.assertEqual(report["actor_frames"], count)
        self.assertEqual(report["layer_rays"], rays)
        self.assertEqual(report["paired"], pairs)
        self.assertEqual(report["open_directions"], rays - pairs)

    def test_clink_rejects_a_switch_of_cup_hand(self):
        import sweep_clink as fit

        rig = json.loads(Path(__file__).with_name("kanpai-sweep-rig.json").read_bytes())
        for k in fit.SHOTS:
            for who in fit.CAST:
                fit.check_hand(who, rig[k]["actors"][who])
        actor = rig["28a"]["actors"]["Junior"]
        actor["prop_space_bone_error_mm"] = {".R": 0.0}
        with self.assertRaisesRegex(ValueError, "cup hand"):
            fit.check_hand("Junior", actor)
        actor["prop_space_bone_error_mm"] = {".L": 2.0}
        with self.assertRaisesRegex(ValueError, "grip"):
            fit.check_hand("Junior", actor)

    def test_fit_uses_the_insert_camera_clock(self):
        from sweep_sections import source_time

        self.assertEqual(source_time(1, 127, 116), 1.0)
        self.assertEqual(source_time(59, 127, 116), 64.5)
        self.assertAlmostEqual(source_time(116, 127, 116), 126.90517241379311)
        self.assertEqual(source_time(218, 218, 218), 218.0)
        with self.assertRaises(ValueError):
            source_time(117, 127, 116)

    def test_interpolate_at_fixed_material_height(self):
        import sweep_sections as gauge

        angle = np.arange(24) * np.pi / 12
        ring = np.column_stack((0.043 * np.cos(angle), 0.034 * np.sin(angle)))
        edges = np.column_stack((np.arange(24), np.arange(24) + 24))
        q = np.vstack((ring, ring + [0.005, 0.018]))
        v = np.column_stack((q, np.repeat([0.10, 0.05], 24)))
        points = gauge.loop(v, np.repeat([0.15, 0.35], 24), edges, 0.25)
        np.testing.assert_allclose(points[:, :2], ring + [0.0025, 0.009], atol=1e-9)
        c, d = gauge.compass(points)
        np.testing.assert_allclose(c, [0.0025, 0.009, 0.075])
        np.testing.assert_allclose(d[:16] + d[16:], 0.0, atol=1e-9)
        np.testing.assert_allclose(d[:, 2], 0.0, atol=1e-9)
        with self.assertRaises(ValueError):
            gauge.compass(points, 15)
        with self.assertRaises(ValueError):
            gauge.compass(np.zeros_like(points))

    def test_armhole_opening_is_distinct_from_an_inverted_fold(self):
        import sweep_sections as gauge

        arm = np.full(32, 36.0)
        coat = np.full(32, 42.0)
        coat[0] = np.nan
        coat[1] = 7.0
        note = gauge.compare(arm, coat)
        self.assertEqual((note["arm_chord_mm"], note["sleeve_chord_mm"]), (72.0, 84.0))
        self.assertEqual(note["paired"], 31)
        self.assertEqual(note["fabric_missing"], 1)
        self.assertEqual(note["cloth_before_skin"], 1)
        self.assertEqual(note["minimum_gap_mm"], -29.0)
        empty = gauge.compare(arm, np.full(32, np.nan))
        self.assertEqual(empty["paired"], 0)
        self.assertIsNone(empty["minimum_gap_mm"])
        self.assertIsNone(empty["sleeve_chord_mm"])

    def test_do_not_count_an_unseen_section_as_passed(self):
        import sweep_sections as gauge

        a = np.full(32, 40.0)
        b = a + 2.0
        b[:3] = np.nan
        scan = [
            dict(station=k, outer=gauge.compare(a, b), lining=gauge.compare(a, b))
            for k in gauge.STATIONS
        ]
        row = dict(tick=3, arms={".L": scan, ".R": scan}, view_rays={".L": 0, ".R": 0})
        sample = gauge.summary([row])
        gauge.require_fit(sample, 1)
        self.assertEqual(sample[".L"]["outer"]["least_paired"], 29)
        with self.assertRaises(ValueError):
            gauge.require_fit(sample, 2)
        with self.assertRaises(ValueError):
            gauge.summary([row, row])
        for defect in (a - 0.1, np.full(32, np.nan)):
            scan[0]["lining"] = gauge.compare(a, defect)
            with self.assertRaises(ValueError):
                gauge.require_fit(gauge.summary([row]), 1)
        scan[0]["station"] = scan[-1]["station"]
        with self.assertRaises(ValueError):
            gauge.summary([row])

    def test_armhole_allowance_mirrors_without_moving_the_placket(self):
        from sweep_inset import armpit, shirt

        pivot = np.array([0.15, -0.05, 1.28])
        base = np.array([pivot, [0.0, -0.05, 1.28], [0.196, -0.05, 1.28]])
        span = 0.156
        distances = [0.115, 0.074, 0.058]
        right = armpit(-base, -pivot, -1, distances, 0.032, span)
        left = armpit(base, pivot, 1, distances, 0.032, span)
        np.testing.assert_allclose(right, left)
        np.testing.assert_allclose(left, [1, 0, 0])
        mask = shirt(base, pivot + [0, 0, 0.055], 1, span)
        self.assertGreater(mask[0], 0.89)
        self.assertEqual(mask[1], 0.0)


class WardrobeLedger(unittest.TestCase):
    @staticmethod
    def scan(shot, name):
        from sweep_sections import STATIONS, RAYS, source_time, compare

        x = np.full(RAYS, 0.04)
        valid = compare(x, x + 0.004)
        slices = [dict(station=k, outer=valid, lining=valid) for k in STATIONS]
        samples = LENGTH[shot] + 2
        results = [
            dict(
                tick=i,
                source_time=round(source_time(i, samples, LENGTH[shot]), 6),
                arms={".R": slices, ".L": slices},
                view_rays={".R": 0, ".L": 0},
            )
            for i in range(1, LENGTH[shot] + 1)
        ]
        return dict(
            shot=shot,
            actor=name,
            samples=samples,
            frames=LENGTH[shot],
            original_fit=False,
            results=results,
        )

    def test_inset_follows_the_sewn_sleeve_on_either_side(self):
        from sweep_inset import sleeve_names

        for name in ("Indigo sleeve", "Set sleeve", "Bunched sleeve", "Lantern"):
            left, right = [SimpleNamespace(name=name + tag, sleeve=True) for tag in (".L", ".R")]
            front = SimpleNamespace(name="Jinbei.R", sleeve=False)
            self.assertEqual(
                sleeve_names([right, front, left]), {".L": left.name, ".R": right.name}
            )
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                sleeve_names([front, left])
            with self.assertRaisesRegex(ValueError, "Ambiguous"):
                sleeve_names([left, right, right])

    def test_armhole_and_post_subdivision_repairs_do_not_shadow_each_other(self):
        from sweep_inset import ALLOWANCE
        from sweep_sleeve import FINISHED_FIT, LINING_CLEARANCE, ease_inset

        self.assertFalse(set(FINISHED_FIT).intersection(ALLOWANCE))
        for (k, who), repairs in FINISHED_FIT.items():
            a = SimpleNamespace(who=who, take=SimpleNamespace(shot=k))
            fitted = ease_inset(a)
            self.assertEqual(fitted, repairs)
            self.assertIsNot(fitted, repairs)
            for side, (clearance, width) in repairs.items():
                self.assertIn(side, (".L", ".R"))
                self.assertTrue(0 < clearance < width)
        for (k, who, tag), gap in LINING_CLEARANCE.items():
            if (k, who) in FINISHED_FIT:
                self.assertIn(tag, FINISHED_FIT[k, who])
            else:
                self.assertGreater(ALLOWANCE[k, who][int(tag == ".L")], 0)
            self.assertGreater(gap, 0)

    def test_section_failures_and_angled_views_are_preserved(self):
        from sweep_fittings import publish
        from sweep_sections import compare, RAYS

        x = self.scan("19", "Junior")
        rig = {"19": {"actors": {"Junior": {"ticks": x["samples"]}}}}
        ok = publish(rig, [x], ["19"], strict=True)
        self.assertEqual(ok["counts"]["sections"], 116 * 8)
        self.assertEqual(ok["counts"]["paired"], 116 * 8 * 2 * RAYS)
        self.assertEqual(ok["review"], [])
        section = x["results"][40]
        ray = np.full(RAYS, 0.04)
        failed = dict(section["arms"][".R"][0], lining=compare(ray, ray - 0.002))
        section["arms"][".R"] = [failed] + section["arms"][".R"][1:]
        section["view_rays"][".L"] = 3
        info = publish(rig, [x], ["19"])
        self.assertEqual(info["review"], [["19", "Junior"]])
        defect = info["shots"]["19"]["Junior"]["review"]
        self.assertEqual(defect[".L views"], [[41, 3]])
        self.assertEqual(defect[".R lining"]["frames"], [41])
        with self.assertRaisesRegex(ValueError, "Review these fittings"):
            publish(rig, [x], ["19"], strict=True)
        with self.assertRaisesRegex(ValueError, "repeated"):
            publish(rig, [x, x], ["19"])
        with self.assertRaisesRegex(ValueError, "Missing performance"):
            publish(rig, [], ["19"])
        x["results"][10]["source_time"] = 11.0
        with self.assertRaisesRegex(ValueError, "clock"):
            publish(rig, [x], ["19"])

    def test_diagnostic_reports_missing_skin_separately_from_open_cloth(self):
        from sweep_fittings import publish
        from sweep_sections import RAYS, compare

        x = self.scan("16", "Lead")
        skin = np.full(RAYS, 0.04)
        cloth = skin + 0.005
        skin[:3] = np.nan
        cloth[2:4] = np.nan
        start = x["results"][0]["arms"][".L"]
        x["results"][0]["arms"][".L"] = [dict(start[0], outer=compare(skin, cloth))] + start[1:]
        rig = {"16": {"actors": {"Lead": {"ticks": x["samples"]}}}}
        for opts in ({}, {"strict": True}):
            with self.assertRaisesRegex(ValueError, "Incomplete skin"):
                publish(rig, [x], ["16"], **opts)
        d = publish(rig, [x], ["16"], diagnostic=True)
        self.assertEqual(d["review"], [["16", "Lead"]])
        self.assertEqual(d["counts"]["open_directions"], 1)
        self.assertEqual(d["counts"]["missing_skin"], 3)
        self.assertEqual(d["counts"]["paired"], d["counts"]["layer_rays"] - 4)

    def test_tray_near_plane_includes_the_whole_elbow_triangle(self):
        from sweep_sections import upper_arm_margin

        eye, look = np.zeros(3), np.array([0.0, 0.0, 1.0])
        camera = (eye, look, 50.0, 1.0)
        faces = np.array([[0, 1, 2], [2, 3, 4]])
        arc = np.array([0.1, 0.8, 1.02, 1.3, 1.9])
        v = np.array([[0.0, 0.0, z] for z in (0.5, 0.7, 0.98, 1.05, 1.4)])
        self.assertAlmostEqual(upper_arm_margin(v, faces, arc, camera), 0.02)
        v[2, 2] = 1.04
        self.assertAlmostEqual(upper_arm_margin(v, faces, arc, camera), -0.04)
        with self.assertRaisesRegex(ValueError, "Missing upper arm"):
            upper_arm_margin(v, faces, arc + 1, camera)

    def test_tray_insert_ends_at_the_exit(self):
        from sweep_fittings import assess

        x = self.scan("10", "Host")
        x["results"][61]["view_rays"][".R"] = 1
        data, counts = assess(x, x["samples"])
        self.assertEqual(data["frames"], 61)
        self.assertEqual(counts["actor_frames"], 61)
        self.assertFalse(data["review"])
        x["results"][60]["view_rays"][".R"] = 1
        self.assertEqual(assess(x, x["samples"])[0]["review"][".R views"], [[61, 1]])


class SeatedCoat(unittest.TestCase):
    def test_section_interpolates_edges_in_the_same_plane(self):
        from sweep_edge import section

        vertices = np.array([[1, 0, 2], [-1, 4, 2], [-1, 0, 4], [-1, 2, 2]], float)
        triangles = np.array([[0, 1, 2], [1, 2, 3]])
        np.testing.assert_allclose(section(vertices, triangles, 0), [[[2, 2], [0, 3]]])
        self.assertEqual(section(vertices, triangles, 3).shape, (0, 2, 2))
        # Only touching one vertex leaves no measurable cross-section.
        self.assertEqual(section(-vertices, triangles, -1).shape, (0, 2, 2))

    def test_belt_and_hardware_move_together_in_both_clinks(self):
        for shot in ("11", "28a"):
            for name in (
                "Keeper | Senior.004",
                "Bar tack.040",
                "Leather belt",
                "Buckle",
                "Pin.002",
            ):
                self.assertEqual(table.classify(name, "Senior", shot), "waist")
            self.assertEqual(table.classify("Pin.002", "Junior", shot), "inside")
            self.assertEqual(table.classify("Pinky", "Senior", shot), None)
            self.assertEqual(table.classify("Shirt front.L", "Senior", shot), "inside")
            self.assertEqual(table.classify("Blade", "Senior", shot), "chest")

    def test_parked_forearm_follows_the_clap_in_either_cake_take(self):
        from sweep_sleeve import rest_pressure

        for shot, end, fall in (("10", 23, 14), ("26", 182, 10)):
            t = SimpleNamespace(shot=shot, who="Senior", F=LENGTH[shot])
            load = rest_pressure(t)
            self.assertTrue(np.all(load[:end] == 1.0))
            self.assertTrue(np.all(np.diff(load[end - 1 : end + fall]) < 0.0))
            self.assertTrue(np.all(load[end + fall - 1 :] == 0.0))

    def test_table_triangle_can_cross_even_with_all_vertices_far_outside(self):
        # This first panel straddles a board, with no vertex near the actual desk.
        points = np.array(
            [
                [-2.0, 0.1, 0.5],
                [2.0, 0.1, 0.5],
                [2.0, 0.9, 0.5],
                [3.0, 0.3, 0.9],
                [3.0, 0.3, 0.1],
                [0.4, 1.0000001, 0.5],
                [0.0, 2.0, 0.4],
                [0.8, 2.0, 0.6],
            ]
        )
        tri = np.array([[0, 1, 2], [1, 3, 4], [5, 6, 7]], np.int32)
        verts, kept = table.crossing_mesh(points, tri, np.zeros(3), np.ones(3))
        np.testing.assert_array_equal(verts[kept], points[tri[[0, 2]]])
        empty, none = table.crossing_mesh(points, tri[1:2], np.zeros(3), np.ones(3))
        self.assertEqual((len(empty), len(none)), (0, 0))

    def test_table_broad_phase_keeps_every_overlapping_triangle_bounds(self):
        rng = np.random.default_rng(983)
        points = rng.normal(size=(800, 3))
        triangles = rng.integers(0, len(points), (3000, 3), dtype=np.int32)
        lo, hi = np.array([-0.44, -0.2, 0.55]), np.array([0.8, 0.2, 0.59])
        verts, kept = table.crossing_mesh(points, triangles, lo, hi)
        tri = points[triangles]
        mask = ((tri.max(axis=1) >= lo - 2e-6) & (tri.min(axis=1) <= hi + 2e-6)).all(axis=1)
        np.testing.assert_array_equal(verts[kept], tri[mask])

    def test_table_rejection_handles_different_face_sizes_and_plane_tolerance(self):
        # Each face can miss a different plane. A single crossing quad among
        # triangles and pentagons must still send us to the real Blender mesh.
        p = np.array(
            [
                [-2, 0, 0],
                [-2, 0, 1],
                [-2, 1, 1],
                [-2, 1, 0],
                [0, 2, 0],
                [1, 2, 0],
                [1, 2, 1],
                [0.5, 2, 1.1],
                [0, 2, 1],
                [2, 1, 1],
                [2, 1, 0],
                [2, 0, 1],
            ],
            float,
        )
        starts = np.array([0, 4, 9], np.int32)
        index = np.arange(len(p), dtype=np.int32)

        def check():
            return table.may_cross(p, np.zeros(3), np.ones(3), index, starts)

        self.assertFalse(check())
        index[1] = 9
        self.assertTrue(check())
        index[1] = 1
        p[5, 1] = 1.0000001
        self.assertTrue(check())

    def test_table_polygon_rejection_cannot_drop_a_triangle_for_either_diagonal(self):
        rng = np.random.default_rng(8178)
        lo, hi = np.zeros(3), np.ones(3)
        c = np.arange(4, dtype=np.int32)
        starts = np.array([0], dtype=np.int32)
        diagonals = np.array([[0, 1, 2], [0, 2, 3], [0, 1, 3], [1, 2, 3]], np.int32)
        rejected = 0
        for points in rng.uniform(-3, 4, (512, 4, 3)):
            if not table.may_cross(points, lo, hi, c, starts):
                rejected += 1
                self.assertFalse(len(table.crossing_mesh(points, diagonals, lo, hi)[1]))
        self.assertGreater(rejected, 0)

    def test_table_and_lap_are_rechecked_after_inserting_pickups(self):
        from sweep_edit import seating_checks

        senior = dict(lap=[], mm=4.8445, nearest="Coat forepart.L | Senior")
        row = dict(
            shot="11",
            index=51,
            sleeve_rays={"Senior": [], "Lead": []},
            clearances={"Senior": senior},
        )
        with self.assertRaisesRegex(ValueError, "Missing table check"):
            seating_checks([row])
        row["clearances"]["Lead"] = {}
        tables, lap = seating_checks([row])
        self.assertEqual(tables["Senior"]["frame"], 51)
        self.assertEqual(lap["panel_pairs"], 6)
        # A stitch can cross the lip even when all its vertices are outside.
        senior["touch"] = [["Saddle stitch.004", "inside", 0.2302, 0, 30]]
        with self.assertRaisesRegex(ValueError, "Inspect table edge"):
            seating_checks([row])
        self.assertEqual(seating_checks([dict(shot="06")]), ({}, None))

    def test_lap_and_table_must_clear_together(self):
        from sweep_lap import validate

        # A belt loop moved up with the coat, without intersecting the trousers.
        hit = ["Keeper | Senior.004", "inside", -10.1631, 451, 62]
        info = dict(frames=[28, 29], intersections=[], edge=[[28, 1.3, []], [29, 0.9, []]])
        validate(info)
        with self.assertRaisesRegex(ValueError, "every lap frame"):
            validate(dict(info, edge=info["edge"][:1]))
        with self.assertRaisesRegex(ValueError, "Trousers"):
            validate(dict(info, intersections=[[29, "Pocket flap.L", 2]]))
        with self.assertRaisesRegex(ValueError, "Table"):
            validate(dict(info, edge=[info["edge"][0], [29, hit[2], [hit]]]))
        with self.assertRaisesRegex(ValueError, "Shirt"):
            validate(dict(info, shirt={"sides": {".R": {"review": [[29, 1]]}}}))

    def test_desktop_lap_requires_coverage_without_the_pub_fold(self):
        from sweep_lap import active
        from sweep_edit import lap_summary

        self.assertFalse(active(SimpleNamespace(shot="19", who="Senior", seated=True)))
        row = dict(shot="19", index=116, clearances={"Senior": {}})
        with self.assertRaisesRegex(ValueError, "Missing trouser check"):
            lap_summary([row])
        row["clearances"]["Senior"]["lap"] = []
        self.assertEqual(lap_summary([row])["panel_pairs"], 6)

    def test_free_corner_softens_with_the_opening_and_back_held(self):
        from sweep_lap import return_fold

        points = np.zeros((2, 29, 27, 3))
        points[..., 0] = -0.29
        points[..., 2] = np.linspace(1.15, 0.66, 29)[None, :, None]
        correction = return_fold(points)
        np.testing.assert_allclose(correction[:, :, [0, -1]], 0, atol=1.0e-10)
        np.testing.assert_allclose(correction[:, :12], 0, atol=1.0e-10)
        self.assertGreater(correction[0, -1, 7, 0], 0.03)
        self.assertLess(correction[0, -1, 7, 2], -0.03)
        np.testing.assert_array_equal(correction[0], correction[1])

    def test_waist_contact_and_table_contact_are_independent(self):
        from sweep_edit import table_summary, lap_summary

        payload = dict(mm=5.2, nearest="Set sleeve.L | Senior")
        row = dict(shot="10", index=41, clearances={"Senior": payload})
        self.assertEqual(table_summary([row])["Senior"]["touch"], [])
        with self.assertRaisesRegex(ValueError, "Missing trouser check"):
            lap_summary([row])
        payload["lap"] = [["Coat forepart.L", 4]]
        with self.assertRaisesRegex(ValueError, "coat on trousers"):
            lap_summary([row])
        payload["lap"] = []
        self.assertEqual(lap_summary([row])["panel_pairs"], 6)
        self.assertIsNone(lap_summary([dict(row, shot="16")]))


class CameraTests(unittest.TestCase):
    def test_outline_hits_interpolated_edges_and_keeps_the_highest(self):
        import sweep_outline as outline

        points = np.array([[0, 4], [6, 10], [6, 20], [0, 30]], dtype=float)
        contour = outline.top(points, np.array([[0, 1, 2], [0, 2, 3]]), np.array([1, 3, 5]))
        np.testing.assert_allclose(contour, [5, 7, 9])
        result = outline.metrics(0.125 * (555 - outline.GRID) + 510)
        self.assertEqual(result, {"turn_deg": 0.0, "rise_px": 0.0})
        with self.assertRaisesRegex(ValueError, "covers"):
            outline.metrics(np.full(outline.GRID.shape, np.inf))

    def test_relief_tracks_the_clavicle_on_the_loaded_side_only(self):
        h = np.array([-0.060, -0.030, 0.0])
        for shot in ("11", "28a", "21"):
            t = SimpleNamespace(shot=shot, who="Lead", props={".R": None})
            np.testing.assert_allclose(
                motion.cup_relief(t, ".R", h), [0, 0.5, 1] if shot != "21" else [0, 0, 0]
            )
            np.testing.assert_array_equal(motion.cup_relief(t, ".L", h), np.zeros(3))

    def test_junior_reaches_before_the_loaded_shoulder_settles(self):
        heights = np.array([-0.022, 0, 0.021])
        for shot in ("11", "28a", "09", "20", "21", "28d"):
            t = SimpleNamespace(shot=shot, who="Junior", props={".L": None})
            target = [0.0, 0.435, 0.87] if shot in ("11", "28a") else [0, 0, 0]
            np.testing.assert_allclose(motion.cup_relief(t, ".L", heights), target)
            np.testing.assert_array_equal(motion.cup_relief(t, ".R", heights), np.zeros(3))
            t.props = {}
            np.testing.assert_array_equal(motion.cup_relief(t, ".L", heights), np.zeros(3))

    def test_seam_taper_does_not_move_the_lower_sleeve(self):
        from sweep_sleeve import turn_seam

        center = np.array([-0.18, 0.0, 1.39])
        base = center + np.array([[0.0, 0.0, 0.0], [0.01, 0.01, -0.1]])
        cloth, piping = [turn_seam(base, center, trim) for trim in (False, True)]
        np.testing.assert_allclose(cloth[1], base[1])
        self.assertAlmostEqual(1000 * (base[0, 2] - cloth[0, 2]), 2.10)
        self.assertAlmostEqual(1000 * (cloth[0, 2] - piping[0, 2]), 0.95)

    def test_hair_jobs_are_drained_when_a_pickup_skips_a_frame(self):
        import strand_tasks

        events = []

        class Worker:
            def submit(self, f, time):
                events.append(("submit", time))
                return SimpleNamespace(result=lambda: f(time))

        class Style:
            def prepare(self, time):
                events.append(("fill", time))
                return time

        cache = {}
        worker, hair = Worker(), [Style()]
        t = 1 + 127 / 116
        strand_tasks.prefetch(cache, worker, hair, t)
        with self.assertRaisesRegex(ValueError, "preceding"):
            strand_tasks.prefetch(cache, worker, hair, t + 1)
        (ready,) = strand_tasks.prepare_at(cache, worker, hair, t)
        self.assertEqual(ready.result(), t)
        self.assertEqual(events, [("submit", t), ("fill", t)])
        strand_tasks.prefetch(cache, worker, hair, 4)
        (ready,) = strand_tasks.prepare_at(cache, worker, hair, 13)
        self.assertEqual(events[-2:], [("fill", 4), ("submit", 13)])
        self.assertEqual(ready.result(), 13)
        self.assertEqual(cache, {})


class Arms(unittest.TestCase):
    def test_two_link(self):
        sh = np.zeros((5, 3))
        wr = sh.copy()
        wr[:, 1] = np.linspace(0.09, 0.49, len(sh))
        p = sh + [1.0, 0.0, -0.62]
        el = motion.hinge(sh, wr, 0.26, 0.24, p)
        np.testing.assert_allclose(length(el - sh), 0.26)
        np.testing.assert_allclose(length(wr - el), 0.24)
        self.assertTrue((el[:, 0] > 0).all())
        with self.assertRaises(ValueError):
            motion.hinge(sh, wr + 0.8, 0.26, 0.24, p)

    def test_high_five_opens_only_the_striking_arm_after_the_board(self):
        f = 124
        sh = np.tile([0.11, -0.08, 1.35], (f, 1))
        el = sh + [0.13, -0.165, 0.022]
        wr = el + [-0.018, -0.085, 0.21]
        for name, s in [("Pony", 1), ("Bob", 1), ("Senior", -1), ("Junior", -1)]:
            hit = np.zeros(f)
            hit[97:106] = 1.0
            t = SimpleNamespace(who=name, sign=s, shot="20", F=f, hit=hit)
            lifted = motion.strike_elbow(t, s, sh, el, wr)
            np.testing.assert_allclose(lifted[:73], el[:73], atol=1e-9)
            np.testing.assert_allclose(length(lifted - sh), length(el - sh), atol=1e-9)
            np.testing.assert_allclose(length(wr - lifted), length(wr - el), atol=1e-9)
            cross = np.cross(el - sh, lifted - sh)
            self.assertGreater(s * np.dot(cross[98], (wr - sh)[98]), 0)
            delta = length(lifted - el)
            self.assertGreater(delta[98], delta[-1])
            self.assertGreater(delta[-1], 0.0)
            self.assertIs(motion.strike_elbow(t, -s, sh, el, wr), el)
        for name, shot in [("Lead", "20"), ("Junior", "10"), ("Senior", "21")]:
            other = SimpleNamespace(who=name, shot=shot)
            self.assertIs(motion.strike_elbow(other, -1, sh, el, wr), el)

    def test_board_marks_travel_with_the_turn_in_both_directions(self):
        from joints import zr

        for n, sign in [("Bob", 1), ("Senior", -1)]:
            world = np.tile(np.eye(4), (5, 1, 1))
            world[:, :3, :3] = zr(sign * np.deg2rad([173, 173, 190, 207, 207]))
            t = SimpleNamespace(who=n, shot="20", world=world)
            gait.board_mark(t)
            np.testing.assert_allclose(t.mark_shift[:2], 0)
            np.testing.assert_allclose(t.mark_shift[2], t.mark_shift[-1] * 0.5)
            np.testing.assert_allclose(t.world[:, :3, 3], t.mark_shift)
            np.testing.assert_allclose(t.world[-1, :3, 3], [*gait.BOARD_MARKS[n], 0.0])
            np.testing.assert_allclose(t.world[:, :3, :3], world[:, :3, :3])
            self.assertLess(t.world[-1, 0, 3] * sign, 0)
        gait.board_mark(SimpleNamespace(who="Lead"))

    def test_office_projection_uses_the_full_sensor_and_divides_by_depth(self):
        m = np.eye(4)
        m[3] = [0, 0, 1, 0]
        points = np.array([[0, 0, 1], [1, 1, 2], [-1, -1, 4]])
        np.testing.assert_allclose(
            audit.projected_xy(m, points), [[640, 360], [960, 180], [480, 450]]
        )
        for z in [-1, 0, np.nan]:
            with self.assertRaises(ValueError):
                audit.projected_xy(m, np.array([[0, 0, z]]))

    def test_compare_old_hand_only_during_shared_contact(self):
        tag = ".R"
        original = {name: np.zeros((124, 2, 3)) for name in audit.tipkeys(tag)}
        after = {name: a.copy() for name, a in original.items()}
        after["Wrist.R"][72, 1, 1] += 0.106
        self.assertEqual(audit.strike_path(original, after, tag, ticks=[105, 106]), 0)
        for invalid in ([], [0], [125], [73]):
            with self.assertRaises(ValueError):
                audit.strike_path(original, after, tag, ticks=invalid)
        after["Finger.5.3.R"][105, 1, 0] += 0.0004
        with self.assertRaises(ValueError):
            audit.strike_path(original, after, tag, ticks=[105, 106])

    def test_strike_audit_tracks_the_knuckles_and_fingertips(self):
        tag = ".L"
        original = {name: np.zeros((124, 2, 3)) for name in audit.tipkeys(tag)}
        after = {name: values.copy() for name, values in original.items()}
        self.assertEqual(audit.strike_path(original, after, tag), 0)
        key = "Finger.5.3.L"
        for endpoint in (0, 1):
            after[key][101, endpoint, 2] = 0.00025
            with self.assertRaises(ValueError):
                audit.strike_path(original, after, tag)
            after[key][101, endpoint, 2] = 0.0
        after[key] = after[key][:-1]
        with self.assertRaises(ValueError):
            audit.strike_path(original, after, tag)
        after.pop(key)
        with self.assertRaises(ValueError):
            audit.strike_path(original, after, tag)

    def test_scapulae(self):
        self.assertEqual(set(motion.STYLE), {"Lead", "Bob", "Junior", "Senior", "Pony", "Host"})
        for who in motion.STYLE:
            (left, x, a, parent), (right, y, b, _) = map(lambda s: motion.helper(who, s), [1, -1])
            self.assertEqual((left, right, parent), ("Scapula.L", "Scapula.R", "Chest"))
            np.testing.assert_array_equal(x * [-1, 1, 1], y)
            np.testing.assert_array_equal(a * [-1, 1, 1], b)

    def test_service_counter(self):
        host = SimpleNamespace(who="Host", shot="21")
        self.assertEqual(table.surface(host), (table.PUB_BAR, 1))
        host.shot = "10"
        self.assertEqual(table.surface(host), (table.PUB_TABLE, -1))

    def test_applause_sleeves_keep_an_outward_pole(self):
        p = np.tile([0.192, -0.072, 0.219], (9, 1))
        w = np.tile([0.075, -0.351, 0.278], (9, 1))
        tip = np.tile([0.216, -0.617, 0.747], (9, 1))
        pole = motion.outside_elbow(p, w, tip, 0.212, 0.23, 1, 0.241)
        e = motion.hinge(p, w, 0.212, 0.23, pole)
        np.testing.assert_allclose(length(e - p), 0.212)
        np.testing.assert_allclose(length(e - w), 0.23)
        self.assertTrue((e[:, 1] < -0.232).all())
        np.testing.assert_allclose(pole @ (w - p)[0], 0.0, atol=1e-7)
        with self.assertRaises(ValueError):
            motion.outside_elbow(p, w + 0.8, tip, 0.212, 0.23, 1, 0.241)

    def test_applause_beats_group_adjacent_frames_and_read_both_mesh_reports(self):
        self.assertEqual(
            audit.impact_bounds({"10": 2.7, "11": 1.2, "19": 1.6}, 2), [(11, 1.2), (19, 1.6)]
        )
        for sample in [{}, {1: 1.2}, {1: 0, 3: 0.6}, {1: None, 3: 0.6}, {1: 0.7, 4: 3.5}]:
            with self.assertRaises(ValueError):
                audit.impact_bounds(sample, 2)
        data = json.loads(Path(__file__).with_name("kanpai-sweep-applause.json").read_text())
        self.assertEqual(set(data), {"Junior", "Senior"})
        for name, item in data.items():
            self.assertEqual(item["ticks"], list(range(1, 219)))
            self.assertEqual(item["props"], 218 * 10 * 41)
            self.assertEqual(item["between_hands"], 218 * 5 * 5)
            self.assertEqual(len(audit.impact_bounds(item["nearest_mm"])), 16)
            self.assertFalse(item["arm_rays"] or item["desk"] or item["intersections"])
            from sweep_sections import require_fit

            require_fit(item["sections"], len(item["ticks"]))
        shirt = data["Senior"]["shirt"]
        self.assertEqual(sum(shirt.values()), 609)
        self.assertFalse(any("Shirt front" in s for s in shirt))

    def test_each_clap_keeps_the_envelope_out_of_the_wrist_path(self):
        self.assertNotIn(("26", "Lead"), motion.APPLAUSE)
        for (k, name), cfg in motion.APPLAUSE.items():
            mid = np.broadcast_to(np.array([0.01, -0.23, 0.22]), (LENGTH[k], 3))
            go, delta, extent = motion.clap_path(k, name, mid, np.full(len(mid), 0.091))
            self.assertAlmostEqual(go.max(), 1.0)
            self.assertAlmostEqual(extent * 1000, cfg[-1])
            self.assertTrue(np.isfinite(delta).all())
            self.assertTrue((delta[go == 0] == 0).all())
            if (k, name) == ("27", "Lead"):
                np.testing.assert_array_equal(go[[0, -1]], 0)
        # An apparently good world-space position can be inside a turned body.
        r = xr(np.linspace(0.5, 1.5, 218))
        center = np.zeros((218, 3))
        center[:, 0] = 2.0
        inside = mul(r, np.array([0.116, -0.079, 0.009])) + center
        outside = mul(r, np.array([0.245, -0.24, 0.045])) + center
        self.assertLess(audit.clap_envelope("10", "Senior", r, center, inside)[0], 0)
        self.assertGreater(audit.clap_envelope("10", "Senior", r, center, outside)[0], 60)

    def test_cake_applause(self):
        edge = table.PUB_TABLE.high
        elbow = np.tile([0.77, edge + 0.043, 0.74], (218, 1))
        before = np.zeros_like(elbow)
        after = before.copy()
        after[39:42, 1] = 0.017
        result = audit.applause_edge(elbow, before, after, edge)
        self.assertEqual(result["elbow_centre_past_edge_mm"], [43.0, 43.0])
        elbow[40, 1] -= 0.014
        with self.assertRaises(ValueError):
            audit.applause_edge(elbow, before, after, edge)
        elbow[40, 1] += 0.014
        after[47, 1] += 0.002
        with self.assertRaises(ValueError):
            audit.applause_edge(elbow, before, after, edge)

    def test_extend_the_wide_jacket_only_at_the_proximal_cut(self):
        select = stage.sleeve.arm_selection
        level = np.array([0.22, 0.25, 0.35, 0.6, 1.1, 2.0, 2.0])
        weight = np.array([0.29, 0.41, 0.41, 0.41, 0.46, 0.51, 0.96])
        original = weight > 0.52
        wide = select("Senior", "10", level, weight)
        np.testing.assert_array_equal(np.flatnonzero(wide != original), [1])
        np.testing.assert_array_equal(select("Junior", "10", level, weight), original)
        for actor in ("Senior", "Host"):
            for shot in ("03", "10", "11", "21", "28a"):
                np.testing.assert_array_equal(select(actor, shot, level, weight), wide)
        np.testing.assert_array_equal(select("Senior", "20", level, weight), wide)
        np.testing.assert_array_equal(select("Pony", "21", level, weight), original)

    def test_cuff_load_tracks_the_side_actually_bent(self):
        active = stage.sleeve.loaded_cuffs
        self.assertEqual(active("21", "Pony"), (".R", ".L"))
        for k in ("17", "28a"):
            self.assertEqual(active(k, "Pony"), (".L",))
        for k, actor in [("20", "Pony"), ("21", "Bob"), ("11", "Junior")]:
            self.assertEqual(active(k, actor), ())

    def test_front_and_back_of_shirt_stay_in_order(self):
        from sweep_shirt import right_tuck

        xy = np.mgrid[-0.26:0.24:101j, -0.21:0.18:79j].reshape(2, -1).T
        base = np.c_[xy, np.full(len(xy), 0.167)]
        origin = np.array([0.07, -0.02, 1.04])
        v = right_tuck(base + origin, origin) - origin
        x, y = xy.T
        self.assertAlmostEqual(v[:, 0].max(), 0.24)
        fixed = x >= -0.062
        np.testing.assert_allclose(v[fixed], base[fixed], atol=1e-12)
        self.assertTrue((abs(v[:, 1]) <= abs(y) + 1e-10).all())
        self.assertGreater(np.max(v[:, 0] - x), 0.04)
        # A hard sign flip at the side could fold the two faces together.
        dx, dy = np.gradient(v.reshape(101, 79, 3), 0.005, axis=(0, 1))
        self.assertGreater(np.cross(dx, dy)[..., 2].min(), 0.25)

    def test_shirt_notch_preserves_orientation_under_both_adjustments(self):
        from sweep_shirt import right_tuck
        from sweep_inset import shirt

        # Sample the right torso with the existing armhole key also active.
        grid = np.mgrid[-0.238:-0.06:0.006, -0.2:0.14:0.009, 0.025:0.295:0.009]
        p = np.moveaxis(grid, 0, -1).reshape(-1, 3)
        socket = np.array([-0.217768, 0.052928, 0.183401])
        for clink in (True, False):
            moved = right_tuck(p, 0, clink=clink)
            moved[:, 0] += 0.030 * shirt(p, socket, -1, -socket[0])
            edges = np.gradient(
                moved.reshape(*grid.shape[1:], 3), 0.006, 0.009, 0.009, axis=(0, 1, 2)
            )
            self.assertGreater(float(np.linalg.det(np.stack(edges, -2)).min()), 0.04)
            self.assertEqual(np.max(moved[:, 2] - p[:, 2]) > 0, clink)

    def test_shirt_coverage_catches_an_integer_rig_clock_in_the_clink(self):
        from sweep_sections import source_time
        from sweep_shirt import report

        n, keys = LENGTH["11"], 127
        sides = {tag: {"tested": 1, "uncovered": 0} for tag in (".R", ".L")}
        rows = [
            dict(tick=i, source_time=round(source_time(i, keys, n), 6), shirt=sides)
            for i in range(1, n + 1)
        ]
        sample = dict(
            shot="11", actor="Senior", samples=keys, results=rows, original_fit=False, frames=n
        )
        self.assertEqual(report([sample])["11"]["keys"], keys)
        with self.assertRaises(ValueError):
            report([sample, sample])
        rows[84]["source_time"] = 85.0
        with self.assertRaisesRegex(ValueError, "Wrong edit clock"):
            report([sample])

    def test_shirt_side_scan_cannot_lose_a_frame_or_underreport_exposure(self):
        from sweep_shirt import summary

        def row(i, hits):
            return dict(
                tick=i,
                shirt={".R": dict(tested=4, uncovered=hits), ".L": dict(tested=0, uncovered=0)},
            )

        checked = summary([row(1, 2), row(2, 0)], 2)
        self.assertEqual(checked["sides"][".R"], dict(tested=8, review=[[1, 2]]))
        self.assertEqual(checked["sides"][".L"]["review"], [])
        for rows in ([row(1, 0)], [row(1, 0), row(1, 0)], [row(1, 5), row(2, 0)]):
            with self.assertRaises(ValueError):
                summary(rows, 2)

    def test_rolled_cuff_carries_only_the_flexing_band(self):
        shoulder = np.array([0.18, 0, 1.4])
        elbow = np.array([0.18, 0, 1.12])
        arc = np.array([0.1, 0.59, 0.72, 0.924, 1.121, 1.42, 2.0])
        surface = shoulder + arc[:, None] * (elbow - shoulder) + [0.021, -0.022, 0.0]
        changes = stage.sleeve.cuff_pressure(surface, arc, shoulder, elbow)
        np.testing.assert_allclose(changes @ (elbow - shoulder), 0, atol=1.0e-9)
        self.assertAlmostEqual(np.linalg.norm(changes[3]), 0.0018, places=6)
        np.testing.assert_allclose(np.delete(changes, 3, axis=0), 0, atol=1.0e-9)

    def test_forearm_pressure_leaves_wrist_elbow_and_fingers_untouched(self):
        elbow = np.array([0.19, -0.06, 1.08])
        axis = np.array([0.003, -0.006, -0.23])
        along = np.array([0.0, 0.135, 0.33, 0.33, 0.55, 1.0, 1.24, 1.58])
        base = elbow + along[:, None] * axis + [0.033, -0.033, 0.0]
        base[3] -= [0.066, -0.066, 0.0]
        delta = stage.sleeve.forearm_pad(base, elbow, elbow + axis)
        np.testing.assert_allclose(delta[[0, 1, 3, 4, 5, 6, 7]], 0.0, atol=1e-10)
        np.testing.assert_allclose(delta @ axis, 0.0, atol=1e-10)
        self.assertAlmostEqual(float(np.linalg.norm(delta[2])), 0.012)

    def test_deltoid_correction_stays_high_on_arm(self):
        stations = np.array([-0.013, 0.06, 0.15, 0.36, 0.45, 1.0, 2.0])
        p = np.array([[0.0, 0.022, -t * 0.20] for t in stations])
        d = stage.sleeve.deltoid_slide(p, stations, [0, 0, -1], np.zeros(3), 0.018)
        np.testing.assert_array_equal(d[[0, 4, 5, 6]], 0.0)
        np.testing.assert_allclose(d[1], [0.0, -0.0022, -0.018])
        self.assertTrue((np.diff((p + d)[:, 2]) < 0.0).all())

    def test_standing_applause_keeps_the_pressure_under_the_sleeve(self):
        # Right arm. x+ faces the chest and y- faces forward.
        root, end = np.array([-0.156, -0.024, 1.33]), np.array([-0.182, -0.029, 1.11])
        height = np.array([0.0, 0.18, 0.35, 0.35, 0.35, 0.66, 1.0, 2.0])
        q = root + height[:, None] * (end - root)
        q[:, 0] += 0.035
        q[1, 1] -= 0.03
        q[2, 0] -= 0.07
        q[4, 1] += 0.026
        d = stage.sleeve.inner_roll(q, height, root, end)
        np.testing.assert_array_equal(d[[0, 2, 5, 6, 7]], 0.0)
        self.assertLess(d[3, 0], 0.0)
        self.assertGreater(d[1, 1], 0.0)
        self.assertAlmostEqual(d[4, 1], 0.0)
        self.assertLess(np.linalg.norm(d, axis=1).max(), 0.013)
        # Scan across the entire section, including the blended boundaries.
        strip = np.tile(root + 0.32 * (end - root), (151, 1))
        strip[:, 0] += np.linspace(-0.041, 0.041, len(strip))
        roll = stage.sleeve.inner_roll(strip, np.full(len(strip), 0.32), root, end)
        self.assertGreater(np.diff((strip + roll)[:, 0]).min(), 0.00024)

        out = stage.sleeve.outer_roll(q, height, root, end)
        np.testing.assert_array_equal(out[[0, 1, 3, 4, 5, 6, 7]], 0.0)
        np.testing.assert_allclose(out[2], [0.002, 0.0, 0.0])

    def test_applause_load_switches_sides_with_adduction(self):
        active = np.array([0.0, 0.75, 1.0, 1.0, 1.0])
        angle = np.array([-0.24, 0.06, 0.1285, 0.19, 0.26])
        axis = np.column_stack((angle, np.zeros_like(angle), -np.sqrt(1.0 - angle**2)))
        inner, outer = stage.sleeve.arm_pressure(active, axis)
        np.testing.assert_allclose(inner + outer, active)
        np.testing.assert_allclose(outer, [0, 0, 0.5, 1, 1])
        np.testing.assert_allclose(inner, [0, 0.75, 0.5, 0, 0])

    def test_junior_under_suit(self):
        block = SimpleNamespace(
            shoulder=[0.24, 0, 0],
            elbow=[0.24, 0, 0.27],
            wrist=[0.24, 0, 0.55],
            arm=[0.05, 0.044, 0.045, 0.033],
        )
        a = SimpleNamespace(shot="10", who="Junior", block=block, suit=True)
        rest = np.array([[0.28, 0, 0.06], [-0.28, 0, 0.06], [0.28, 0, 0.21], [0.27, 0, 0.55]])
        groups = {
            "Chest": np.zeros(4),
            "Arm.L": np.array([1.0, 0, 1, 0]),
            "Arm.R": np.array([0.0, 1, 0, 0]),
            "Wrist.L": np.array([0.0, 0, 0, 1]),
        }
        exposed = stage.sleeve.fit_arm(a, rest, np.zeros(4, bool), np.ones(4), groups)
        self.assertTrue(exposed.all())
        np.testing.assert_allclose(sum(groups.values()), 1.0)
        np.testing.assert_allclose(groups["Chest"], [0.47, 0.53, 0, 0])
        np.testing.assert_allclose(groups["Wrist.L"], [0, 0, 0, 1])

    def test_guard_excludes_hands(self):
        for who in motion.STYLE:
            for shot in table.PUB:
                self.assertIsNone(table.classify("Arm.L | " + who, who, shot))
                self.assertIsNone(table.classify("Glass", who, shot))
                self.assertEqual(table.classify("Trouser", who, shot), "lap")
                self.assertEqual(
                    table.classify("Lining | Coat forepart.R | " + who, who, shot), "chest"
                )
        self.assertEqual(table.classify("Bunched sleeve.R | Pony", "Pony", "03"), "chest")
        self.assertEqual(table.classify("Bunched sleeve.R | Pony", "Pony", "11"), "arm")
        for trim in ("Pin.001", "Punch.002", "Bar tack", "Saddle stitch"):
            self.assertEqual(table.classify(trim, "Pony", "11"), "inside")
        self.assertEqual(table.classify("Chain stitch.001", "Pony", "11"), "chest")
        self.assertIsNone(table.classify("Pinky", "Pony", "11"))


@unittest.skipUnless(ROOT, "Set KANPAI_SWEEP to run production cache checks")
class Production(unittest.TestCase):
    def test_toast_constraints(self):
        work = Path(ROOT)
        for who in motion.STYLE:
            t = Take(work / "motion", "11", who)
            count = len(t.parents)
            a = audit.check(t, work)
            self.assertEqual(a["bones"], count + 2)
            self.assertLess(a["max_joint_gap_mm"], 0.001)
            if who == "Host":
                self.assertEqual(set(a["counter_lift_deg"]), {".L", ".R"})
                self.assertLess(max(a["counter_lift_deg"].values()), 15)
                self.assertTrue(0 < a["counter_elbow_deg"] < 18)
                e = audit.point(t.world, t.at("Forearm.R"))
                self.assertGreater(e[:, 2].min(), table.PUB_BAR.top + 0.067)
            else:
                self.assertLess(a["clink_wrist_shift_mm"], 0.001)
            for err in a.get("prop_space_bone_error_mm", {}).values():
                self.assertLess(err, 0.001)
            if who in ("Junior", "Senior", "Bob", "Pony"):
                self.assertGreater(t.seating["back_mm"], 65)
                self.assertLess(t.seating["rise_mm"], 31)
            with self.assertRaises(ValueError):
                motion.perform(t)

    def test_serving_lean_preserves_tray(self):
        from celebrate import delivery

        work = Path(ROOT)
        t = delivery(work)
        before = t.platter.copy()
        finger = t.world_at("Finger.5.3.L", 1)
        record = audit.check(t, work)["tray"]
        self.assertTrue(37 < record["max_lean_deg"] < 62)
        self.assertLess(record["shoes_fixed_mm"], 0.001)
        self.assertLess(record["wrist_shift_mm"], 0.001)
        np.testing.assert_array_equal(t.platter, before)
        np.testing.assert_allclose(finger, t.world_at("Finger.5.3.L", 1), atol=1.0e-7)
        for s in gait.SIDES:
            a, m = gait.shoe(t, s)
            self.assertLess(abs(np.diff(a, axis=0)).max(), 1.0e-7)
            self.assertLess(abs(np.diff(m, axis=0)).max(), 1.0e-7)

    def test_snow(self):
        work = Path(ROOT)
        t = Take(work / "motion", "30b", "Lead")
        stats = audit.check(t, work)["feet"]
        self.assertGreater(len(stats["load"]["landings"]), 1)
        plants = t.powder_steps
        self.assertEqual([(r[0], r[1]) for r in plants[:2]], [(1, ".L"), (1, ".R")])
        self.assertEqual([r[0] for r in plants[2:]], stats["load"]["landings"])
        self.assertEqual(len(plants), 14)
        for shot, side, x, y, angle, profile in plants[2:]:
            self.assertEqual(side, ".L" if y > 0 else ".R")
            self.assertTrue(abs(angle) < 0.05)
            curve = np.array(profile)[:, 1:]
            np.testing.assert_array_equal(curve[0], 0.0)
            np.testing.assert_array_equal(curve[-1], 1.0)
            self.assertTrue((np.diff(curve, axis=0) >= 0).all())
            self.assertTrue((curve[:, 0] > curve[:, 1]).any())
            self.assertEqual(next(tick for tick, h, b in profile if h == 1.0), shot)
        for tag in gait.SIDES:
            steps = np.array([x for _, s, x, *_ in plants if s == tag])
            np.testing.assert_allclose(np.diff(steps), 1.0484, atol=0.002)
        self.assertLess(max(s["max_contact_slip_mm"] for s in stats["after"].values()), 0.002)
        self.assertGreater(max(s["max_contact_slip_mm"] for s in stats["before"].values()), 1.0)


if __name__ == "__main__":
    unittest.main()
