"""Check coverage, timecodes and billing without a worker or a frame cache."""

import csv
from decimal import Decimal
from pathlib import Path
import tempfile
import unittest

import compare
import release
from score import BOUNDS, CASTING, IDS, LENGTH, TOTAL


class Release(unittest.TestCase):
    def setUp(self):
        shots, sources = [], []
        for k in IDS:
            start, end = BOUNDS[k]
            source = k if k in CASTING else f"{k}-001-{LENGTH[k]:03}"
            shots.append(
                dict(
                    shot=k,
                    accepted=end - start,
                    device="casting" if k in CASTING else "gpu" if k == "02" else "cpu",
                    parts=[dict(id=source, sha256="x")],
                )
            )
            sources.append(
                dict(shot=k, frames=end - start, start=start, source=source + ".mp4", sha256="x")
            )
        self.original = dict(sources=sources)
        self.checks = dict(shots=shots, decode_check=True, summary=dict(count=TOTAL))
        self.costs = dict(
            posted_usd="0.3",
            batches=[
                dict(shot="02", closed=True, posted_usd="0.1"),
                dict(shot="02", closed=True, posted_usd="0.2"),
            ],
        )

    def sheet(self):
        return list(release.rows(self.original, self.checks, self.costs))

    def test_intervals(self):
        rows = self.sheet()
        self.assertEqual(len(rows), 36)
        self.assertEqual(rows[0][2], "00:00:00:00")
        self.assertEqual(rows[-1][3], "00:03:17:15")
        self.assertTrue(all(a[3] == b[2] for a, b in zip(rows, rows[1:])))
        self.assertEqual(sum(r[5] for r in rows), 4940)
        self.assertEqual(sum(r[5] for r in rows if r[7] == "casting"), 523)
        self.assertEqual(release.timecode(90000), "01:00:00:00")

    def test_replacement_keeps_cost(self):
        self.assertEqual(self.sheet()[1][-1], "0.3")
        self.checks["shots"][1]["device"] = "cpu"
        self.assertEqual(self.sheet()[1][-1], "0.3")

    def test_reference_timing(self):
        pairs = compare.positions(dict(shots=IDS, frames=TOTAL, master=True))
        self.assertEqual(len(pairs), 36)
        for k, edit, full in pairs:
            self.assertEqual(edit, full)
            self.assertEqual(round(full * 25), BOUNDS[k][0] + compare.FRAMES[k] - 1)
        ids = ["09", "30b"]
        excerpt = dict(shots=ids, frames=sum(LENGTH[k] for k in ids), master=False)
        for k, edit, full in compare.positions(excerpt):
            self.assertLess(edit, full)
            self.assertEqual(full, pairs[IDS.index(k)][2])
        for invalid in [dict(master=True), dict(frames=1), dict(shots=ids[::-1])]:
            with self.assertRaises(ValueError):
                compare.positions(excerpt | invalid)

    def test_reject_inconsistent_sources(self):
        for field, value in [
            ("start", 1),
            ("source", "bad.mp4"),
            ("frames", 0),
            ("shot", "02"),
            ("sha256", "bad"),
        ]:
            with self.subTest(field=field):
                part = self.original["sources"][0]
                old = part[field]
                part[field] = value
                with self.assertRaises(ValueError):
                    self.sheet()
                part[field] = old

    def test_reject_unsettled_or_uninspected(self):
        for obj, key, bad in [
            (self.checks, "decode_check", False),
            (self.costs, "posted_usd", "0.31"),
            (self.costs["batches"][0], "posted_usd", None),
            (self.costs["batches"][0], "closed", False),
        ]:
            with self.subTest(key=key):
                old = obj[key]
                obj[key] = bad
                with self.assertRaises(ValueError):
                    self.sheet()
                obj[key] = old

    def test_download(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "download.mp4"
            path.write_bytes(b"test")
            meta = dict(bytes=4, sha256=release.digest(path))
            release.file_check(path, meta)
            for wrong in [b"tes", b"tent"]:
                path.write_bytes(wrong)
                with self.assertRaisesRegex(ValueError, "mismatch"):
                    release.file_check(path, meta)
            path.write_bytes(b"version https://git-lfs.github.com/spec/v1\n")
            with self.assertRaisesRegex(ValueError, "pointer"):
                release.file_check(path, meta)

    def test_published_table(self):
        root = Path(__file__).resolve().parent
        published = root / "cuts.csv"
        if not published.exists():
            self.skipTest("No published sheet in this checkout")
        original = release.read(root / (release.STEM + ".json"))
        costs = release.read(root / "costs.json")
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "cuts.csv"
            release.table(root, original, target)
            self.assertEqual(published.read_bytes(), target.read_bytes())
            with target.open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.reader(f))[1:]
            self.assertEqual(
                sum(Decimal(row[-1] or "0") for row in rows), Decimal(costs["posted_usd"])
            )


if __name__ == "__main__":
    unittest.main()
