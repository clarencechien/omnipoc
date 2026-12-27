"""Boundary, freshness and coverage checks for the 28d room pass."""

from copy import deepcopy
import json
import unittest

from cheers_sections import M, N, windows, combine, check_sections


class RoomBlocks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = json.loads((M / "cheers-table-clearance.json").read_bytes())
        # Partition measured distances from the original table take for a
        # regression fixture. Full counts are assigned only to the first part
        # here so the test does not rely on a specific Blender traversal order.
        cls.parts = []
        for index, dates in enumerate(windows()):
            block = dict(cls.original)
            block["samples"] = deepcopy(cls.original["samples"][3 * (dates[0] - 1) : 3 * dates[-1]])
            block["hands"] = {
                n: dict(row, frames=dates[-1], material_frames=dates[-1])
                for n, row in cls.original["hands"].items()
            }
            block["seconds"] = 0.5
            block["counts"] = {
                k: (v if index == 0 else 1) for k, v in cls.original["counts"].items()
            }
            cls.parts.append(block)

    def test_each_exposure_once(self):
        self.assertEqual([f for group in windows() for f in group], list(range(1, N + 1)))
        self.assertEqual(windows()[-1], [145, 146])
        full = combine(self.parts, "sample")
        self.assertEqual(full["samples"], self.original["samples"])
        self.assertEqual(full["closest"], self.original["closest"])
        self.assertEqual(full["seconds"], 0.5 * len(self.parts))
        for key, value in full["counts"].items():
            self.assertEqual(value, self.original["counts"][key] + len(self.parts) - 1)

    def test_mixed_frames_or_source(self):
        for problem in ["date", "offset", "source", "wrist", "collision"]:
            sample = deepcopy(self.parts)
            middle = sample[3]
            if problem == "date":
                middle["samples"][2]["frame"] -= 1
            if problem == "offset":
                middle["samples"][4]["offset"] = 0.3
            if problem == "source":
                middle["width"] = 640
            if problem == "wrist":
                middle["hands"]["Lead"]["material_frames"] -= 1
            if problem == "collision":
                middle["intersections"] = [[41, 0, "Lead", "Junior"]]
            with self.assertRaises(ValueError):
                combine(sample, "sample")

    def test_incomplete_or_changed_block(self):
        with self.assertRaises(ValueError):
            combine(self.parts[:-1], "sample")
        original = combine(self.parts, "sample")
        for problem in ["checker", "row", "count", "time", "missing"]:
            movie = deepcopy(original)
            if problem == "checker":
                movie["sections"]["checker"] = "x"
            if problem == "row":
                movie["samples"][113]["offset"] += 0.01
            if problem == "count":
                movie["counts"]["triangle_tests"] += 1
            if problem == "time":
                movie["seconds"] -= 0.5
            if problem == "missing":
                movie["sections"]["blocks"].pop()
            with self.assertRaises(ValueError):
                check_sections(movie)

    def test_published_blocks(self):
        proof = M / "cheers-exchange-clearance.json"
        if not proof.is_file():
            self.skipTest("No published exchange yet")
        record = json.loads(proof.read_bytes())
        check_sections(record)
        self.assertEqual(len(record["samples"]), 3 * N)
        self.assertEqual(record["intersections"], [])


if __name__ == "__main__":
    unittest.main()
