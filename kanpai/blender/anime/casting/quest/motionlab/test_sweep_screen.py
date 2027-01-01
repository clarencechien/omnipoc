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
        self.assertEqual(len(cards), 50)
        self.assertEqual(sum(hi - lo + 1 for _, lo, hi, _ in cards), 2275)

    def test_same_pose_before_and_after(self):
        scenes = {r["k"]: r for r in desk.chapters()}

        def ticks(k):
            return [p["tick"] for p in scenes[k]["points"]]

        self.assertEqual(ticks("21"), [56] * 6 + [124])
        self.assertEqual(ticks("26"), [24, 24, 67, 207])
        self.assertEqual(ticks("20")[1:], [99, 105])
        self.assertEqual(ticks("11"), [30, 59, 105, 96])
        self.assertEqual(ticks("12"), [89])
        self.assertEqual(ticks("13"), [86])
        self.assertEqual(ticks("24"), [93])
        self.assertEqual(ticks("28b"), [69])
        self.assertEqual(ticks("17")[0], 56)
        self.assertEqual(len(desk.readings([scenes["21"]], True)), 2)
        self.assertEqual(len(desk.readings(list(scenes.values()), False)), 7)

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
            result = desk.write_screen(target, rows, new, old, file, desk.digest(file))
            self.assertEqual(result["stills"], 91)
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
            self.assertEqual(len(data["images"]), 49)
            self.assertEqual(data["total"], 4940)


if __name__ == "__main__":
    unittest.main()
