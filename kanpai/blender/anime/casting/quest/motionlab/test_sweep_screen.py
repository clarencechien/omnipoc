"""Keep the offline desk aligned with the exact final edit."""

import json
from pathlib import Path
import tempfile
import unittest

import sweep_stage
import sweep_screen as desk
from sweep_compare import BEFORE, AFTER, CAST
from sweep_audit import SHOTS


class Screen(unittest.TestCase):
    def test_each_chapter_and_compare_range(self):
        cuts = desk.chapters()
        self.assertEqual([r["k"] for r in cuts], desk.IDS)
        self.assertEqual([r["k"] for r in cuts if r["new"]], list(SHOTS))
        self.assertEqual(sum(r["n"] for r in cuts if r["new"]), 4129)
        self.assertEqual(sum(r["n"] for r in cuts if not r["new"]), 811)
        source = [(q[0], q[1], q[2], q[6]) for q in BEFORE + CAST + AFTER]
        cards = []
        for r in cuts:
            self.assertEqual((r["start"], r["start"] + r["n"]), desk.BOUNDS[r["k"]])
            self.assertTrue(r["points"])
            for p in r["points"]:
                self.assertLessEqual(p["lo"], p["tick"])
                self.assertLessEqual(p["tick"], p["hi"])
                if r["new"]:
                    cards.append((r["k"], p["lo"], p["hi"], p["title"]))
        self.assertEqual(source, cards)
        self.assertEqual(len(cards), 62)
        self.assertEqual(sum(hi - lo + 1 for _, lo, hi, _ in cards), 2643)

    def test_same_pose_before_and_after(self):
        scenes = {r["k"]: r for r in desk.chapters()}

        def ticks(k):
            return [p["tick"] for p in scenes[k]["points"]]

        self.assertEqual(ticks("03"), [19, 41, 51, 38, 87])
        self.assertEqual(ticks("21"), [56] * 6 + [124])
        self.assertEqual(ticks("26"), [24, 24, 67, 207])
        self.assertEqual(ticks("10"), [8, 19, 82, 152, 183])
        self.assertEqual(ticks("20"), [44, 63, 78, 95, 99, 105])
        self.assertEqual(ticks("11"), [30, 59, 105, 96])
        self.assertEqual(ticks("12"), [89])
        self.assertEqual(ticks("13"), [86])
        self.assertEqual(ticks("05"), [5])
        self.assertEqual(ticks("08"), [1])
        self.assertLessEqual(36, scenes["08"]["points"][0]["hi"])
        self.assertEqual(ticks("15"), [30, 64])
        self.assertEqual(ticks("25"), [62, 107])
        self.assertEqual(ticks("24"), [93])
        self.assertEqual(ticks("28b"), [69])
        self.assertEqual(ticks("19"), [46])
        self.assertEqual(ticks("17")[0], 56)
        self.assertEqual(len(desk.readings([scenes["21"]], True)), 2)
        self.assertEqual(len(desk.readings(list(scenes.values()), False)), 7)

    def test_marks_use_the_edited_shoes_and_include_the_release(self):
        import sweep_marks as events

        chapters = {row["k"]: row for row in desk.chapters()}
        entries = [e for row in chapters.values() for e in row["marks"]]
        steps = [e for e in entries if "sole" in e]
        self.assertEqual(len(entries), 240)
        self.assertIn(
            (54, "草莓旁露出的右手小指"), [(m["tick"], m["name"]) for m in chapters["10"]["marks"]]
        )
        self.assertEqual(
            [e["tick"] for e in chapters["26"]["marks"]],
            [21, 24, 27, 67, 83, 132, 141, 170, 177, 203, 207],
        )
        self.assertEqual(len(steps), 101)
        self.assertEqual(sum("落地" in e["name"] for e in steps), 51)
        for key, row in chapters.items():
            ticks = [e["tick"] for e in row["marks"]]
            self.assertEqual(ticks, sorted(ticks))
            self.assertEqual(bool(ticks), row["new"])
            self.assertTrue(all(1 <= n <= row["n"] for n in ticks))
        self.assertTrue(
            {1, 12, 54, 56, 62, 66, 69, 81, 84, 86}.issubset(
                {q["tick"] for q in chapters["28b"]["marks"]}
            )
        )
        self.assertTrue(
            {29, 46, 68, 97, 115, 116}.issubset({q["tick"] for q in chapters["19"]["marks"]})
        )
        sample = next(
            e
            for e in chapters["30b"]["marks"]
            if "sole" in e and e["tick"] == 12 and "落地" in e["name"]
        )
        self.assertEqual(sample["name"], "主角右腳落地")
        self.assertIn("鞋跟 0.35", sample["sole"])
        feet = events.read()["30b"]
        feet["actors"]["Lead"]["sides"][".R"]["roll"]["transitions"][0]["frame"] = 0
        with self.assertRaises(ValueError):
            events.steps("30b", feet)

    def test_greeting_comparison_follows_both_women(self):
        import sweep_compare as compare

        k, lo, hi, x, y, size, *_ = next(row for row in BEFORE if row[0] == "19")
        bounds = compare.crop(x, y, size)
        reverse = compare.reframe(k, lo, hi)["reverse"]
        self.assertEqual(reverse["tick"], 54)
        self.assertTrue(bounds[2] < 85 < 560 < bounds[2] + bounds[0])
        w, _, left, _ = reverse["crop"]
        self.assertTrue(left < 550 < 1080 < left + w)
        self.assertIn("lt(n,25)", compare.crop_filter(bounds, lo, reverse))
        self.assertEqual(compare.reframe(k, 46, 46), {})

    def test_bind_clean_reel_to_this_edit_and_the_requested_actor(self):
        from copy import deepcopy

        rows = desk.chapters()
        with tempfile.TemporaryDirectory() as d:
            movie = Path(d) / "compare.mp4"
            movie.write_bytes(b"test comparison")
            cards = []
            for k, lo, hi, x, y, size, title, _ in BEFORE + CAST + AFTER:
                cards.append(
                    dict(
                        shot=k,
                        who=title,
                        first=lo,
                        last=hi,
                        source=desk.BOUNDS[k][0] + lo - 1,
                        count=hi - lo + 1,
                        crop=desk.crop(x, y, size),
                        **desk.reframe(k, lo, hi),
                    )
                )
            meta = dict(
                sha256=desk.digest(movie),
                bytes=movie.stat().st_size,
                sources=[desk.SOURCE, "edit"],
                all_before_lyrics={"reference": "clean"},
                dimensions=[1280, 720],
                fps=25,
                frames=2643,
                audio=False,
                cards=cards,
            )

            def read(value):
                movie.with_suffix(".json").write_text(json.dumps(value))
                return desk.comparison_index(movie, "edit", rows)

            index = read(meta)
            self.assertEqual(index["sha"], desk.digest(movie))
            self.assertEqual(len(index["offsets"]), 63)
            self.assertEqual(index["offsets"][0], 0)
            self.assertEqual(index["offsets"][-1], 2643)
            frames = desk.sheet_frames(rows, index["offsets"], ["05", "08", "15", "25"])
            self.assertEqual(frames, [293, 402, 956, 979, 1930, 1947])
            self.assertEqual(
                desk.sheet_frames(rows, index["offsets"], ["21"]),
                [1455, 1509, 1553, 1611, 1663, 1698, 1764],
            )
            for shots in ([], ["30a"], ["15", "15"], ["21", "05", "08", "15", "25"]):
                with self.assertRaises(ValueError):
                    desk.sheet_frames(rows, index["offsets"], shots)
            with self.assertRaises(ValueError):
                desk.sheet_frames(rows, index["offsets"][:-1], ["21"])
            with self.assertRaises(ValueError):
                desk.sheet_frames(rows, [1, *index["offsets"][1:]], ["21"])
            for lo, hi, card in zip(
                index["offsets"][:-1], index["offsets"][1:], cards, strict=True
            ):
                self.assertEqual(hi - lo, card["count"])
            for change in (
                dict(frames=2276),
                dict(fps=24),
                dict(audio=True),
                dict(cards=cards[:-1]),
                dict(sha256="other"),
                dict(sources=[desk.SOURCE, "rehearsal"]),
                dict(all_before_lyrics=None),
            ):
                with self.assertRaises(ValueError):
                    read(dict(meta, **change))
            for key, value in (
                ("who", "wrong"),
                ("crop", [0, 0, 0, 0]),
                ("source", 0),
                ("count", 53),
            ):
                bad = deepcopy(meta)
                bad["cards"][len(BEFORE)][key] = value
                with self.assertRaises(ValueError):
                    read(bad)
            # Different jump participants can share both a length and a start frame.
            swapped = deepcopy(cards)
            idx = len(BEFORE)
            swapped[idx], swapped[idx + 3] = swapped[idx + 3], swapped[idx]
            with self.assertRaises(ValueError):
                read(dict(meta, cards=swapped))

    def test_arms_use_shutter_times_and_both_sides(self):
        import sweep_peaks as peaks
        from sweep_sections import source_time
        from sweep_coverage import stamp

        rig = peaks.load()
        actors = 0
        self.assertEqual(set(rig), set(SHOTS))
        for scene in desk.chapters():
            k, n = scene["k"], scene["n"]
            if not scene["new"]:
                self.assertEqual(scene["arms"], [])
                continue
            self.assertEqual(set(v["who"] for v in scene["arms"]), set(rig[k]["actors"]))
            for v in scene["arms"]:
                actors += 1
                samples = v["samples"]
                times = [source_time(i, samples, n) for i in range(1, n + 1)]
                for tag in [".R", ".L"]:
                    self.assertEqual(len(v[tag]), 3)
                    for tick, deg, i in v[tag]:
                        self.assertLessEqual(
                            abs(i - times[tick - 1]), min(abs(i - u) for u in times) + 1e-8
                        )
                        self.assertGreaterEqual(deg, 0.0)
                        self.assertLessEqual(deg, 180.0)
                        if k == "10" and v["who"] == "Host":
                            self.assertLessEqual(tick, 61)
        self.assertEqual(actors, 83)
        report = peaks.table(rig, SHOTS, desk.LENGTH, desk.BOUNDS, stamp)
        self.assertEqual(sum(line.startswith("| ") for line in report), 85)
        with self.assertRaises(ValueError):
            peaks.nearest(0, 4, 5)
        with self.assertRaises(ValueError):
            peaks.nearest(128, 127, 116)
        with self.assertRaises(ValueError):
            peaks.arms("11", rig["11"], 127)

    def test_encodes_can_share_timeline_but_not_different_takes(self):
        from copy import deepcopy

        root = Path(__file__).resolve().parent
        a = json.loads((root / "kanpai-lift-mv.json").read_bytes())
        part = json.loads((root / "kanpai-sweep-raise.json").read_bytes())["retakes"]["21"]
        a["retakes"] = {"21": part}
        a["replaced"] = {"21": [desk.BOUNDS["21"][0], desk.BOUNDS["21"][1]]}
        b = deepcopy(a)
        b["sha256"] = "0" * 64
        b["retakes"]["21"].update(chapter_crf=19, bytes=200000, sha256="2" * 64)
        desk.same_edit(a, b)
        with self.assertRaises(ValueError):
            desk.same_edit(a, a)
        for key in (
            "soundtrack",
            "unmodified_frames",
            "source_sha256",
            "lyrics_sha256",
            "replaced",
            "fps",
            "languages",
            "subtitle_streams",
        ):
            with self.subTest(field=key), self.assertRaises(ValueError):
                desk.same_edit(a, dict(b, **{key: None}))
        for key in (
            "sources",
            "windows",
            "settings",
            "geometry",
            "count",
            "start",
            "matched_excerpt",
        ):
            c = deepcopy(b)
            c["retakes"]["21"][key] = "stale"
            with self.subTest(field=key), self.assertRaises(ValueError):
                desk.same_edit(a, c)
        a["retakes"]["21"]["matched_excerpt"] = b["retakes"]["21"]["matched_excerpt"] = "4" * 64
        with self.assertRaises(ValueError):
            desk.same_edit(a, b)
        b["retakes"]["21"]["sha256"] = part["sha256"]
        desk.same_edit(a, b)
        self.assertIsNone(desk.second_edition(Path("nothing"), None))

    def test_standalone_document_no_external_resources(self):
        rows = desk.chapters()
        old = {i: "test-a" for i in desk.readings(rows, True)}
        new = {i: "test-b" for i in set(old) | desk.readings(rows, False)}
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "review.html"
            rows[0]["name"] = "</script><b>title"
            file = Path(__file__)
            with self.assertRaises(ValueError):
                desk.write_screen(target, rows, new, {}, file, desk.digest(file))
            alt = dict(filename="hq.mp4", bytes=123, sha="3" * 64)
            result = desk.write_screen(
                target, rows, new, old, file, desk.digest(file), alternate=alt
            )
            self.assertEqual(result["stills"], 115)
            page = target.read_text()
            self.assertNotIn("{{SCREEN}}", page)
            self.assertNotIn("</script><b>title", page)
            self.assertNotIn("https://", page)
            self.assertNotIn("http://", page)
            self.assertIn("default-src 'none'", page)
            self.assertIn("media-src blob:", page)
            self.assertEqual(page.count("</script>"), 2)
            payload = page.split('id="film-data" type="application/json">')[1].split("</script>")[0]
            data = json.loads(payload)
            self.assertEqual(data["scenes"], rows)
            self.assertEqual(data["sha"], desk.digest(file))
            self.assertEqual(data["alternate"], alt)
            self.assertEqual(len(data["images"]), 61)
            self.assertEqual(data["total"], 4940)


if __name__ == "__main__":
    unittest.main()
