"""Checks for the shirt patterns and their independent before/after measurements."""

from copy import deepcopy
import json
from pathlib import Path
import unittest

import numpy as np

from cheers_cuff import FITTINGS
from cheers_tailoring import GAP, ROWS, WATCH, band, check, fit, summarize
from cut_motion import digest


class Shirts(unittest.TestCase):
    def test_periodic_circumference_and_not_a_circular_trim(self):
        self.assertEqual(
            set(GAP), {n + s for n in ("Junior", "Lead", "Senior") for s in (".L", ".R")}
        )
        for name in GAP:
            loss = band(name)
            self.assertEqual(loss.shape, (68,))
            self.assertGreater(np.ptp(loss), 1.2)
            self.assertLess(np.max(abs(loss - np.roll(loss, 1))), 1.25)
            self.assertTrue(np.all((0.5 < loss) & (loss <= 10.61)))

    def test_watch_occupies_only_one_side_of_the_left_cuff(self):
        trim = band("Senior.L")
        self.assertLess(np.max(trim[44:53]), 2.06)
        self.assertGreater(np.min(trim[0:23]), 7.44)
        self.assertGreater(np.min(band("Senior.R")[44:53]), 7.3)

    def test_no_axis_or_length_change_in_either_cuff(self):
        a = np.linspace(-np.pi, np.pi, 68, endpoint=False)[None, :]
        y = np.linspace(0, 19, 16)[:, None]
        axes = np.array([0.0013, -0.0013, -0.0013])
        for sense, tag in ((1, ".L"), (-1, ".R")):
            tangent = np.array([sense * 0.216, -0.104, 1])
            tangent /= np.linalg.norm(tangent)
            q = np.stack(
                np.broadcast_arrays(sense * 39 * np.sin(a), 35 * np.cos(a), y - 6 * np.sin(a)),
                axis=-1,
            )
            q[:, :, :2] += y[:, :, None] * (tangent[:2] / tangent[2])
            copy = q.copy()
            for who in ("Senior", "Junior", "Lead"):
                p = fit(q, axes, who + tag)
                change = p - copy
                np.testing.assert_allclose(change @ tangent, 0, atol=1e-8)
                lengths = 1000 * np.linalg.norm(change * axes, axis=2)
                np.testing.assert_allclose(lengths[-1], band(who + tag))
                np.testing.assert_allclose(lengths[0], band(who + tag) * 0.58)
                np.testing.assert_array_equal(q, copy)
                self.assertTrue(np.all(np.diff(p[:, :, 2], axis=0) > 0))

    def test_wrong_units_and_wrong_mesh(self):
        for shape in [(16, 68, 3), (16, 67, 3)]:
            bad = np.zeros(shape)
            bad[:, :, 2] = np.arange(16)[:, None]
            with self.assertRaises(ValueError):
                fit(bad, np.array([0.001, -0.001, -0.001]), "Junior.L")
        with self.assertRaises(ValueError):
            summarize(np.zeros((len(FITTINGS) - 1, 4, 68)))

    def test_evidence(self):
        m = Path(__file__).resolve().parent
        path = m / "cheers-shirts.json"
        if path.exists():
            data = json.loads(path.read_bytes())
            for src, sha in data["scripts"].items():
                self.assertEqual(sha, digest(m / src))
        else:
            data = dict(
                frames=FITTINGS, rows=ROWS, columns=68, cuts={"original": {}, "fitted": {}}
            )
            for name, measure in GAP.items():
                d = np.broadcast_to(np.roll(np.repeat(measure, 4), -2), (len(FITTINGS), 4, 68))
                data["cuts"]["original"][name] = summarize(d)
                data["cuts"]["fitted"][name] = summarize(0.75 * d)
                for cut in data["cuts"].values():
                    cut[name]["panels"] = ["piping", "return", "shell"]
                    if name == "Senior.L":
                        cut[name]["watch"] = sorted(WATCH)
        check(data)
        for key in ("lost", "wide", "skin", "bad time", "wrong basis", "no band", "no edge"):
            copy = deepcopy(data)
            change = copy["cuts"]["fitted"]["Senior.L"]
            if key == "no band":
                change["watch"].remove("Watch band.L")
            if key == "no edge":
                change["panels"].remove("piping")
            if key == "lost":
                del copy["cuts"]["original"]["Junior.R"]
            if key == "wide":
                change["whole_mm"]["max"] = 42
            if key == "skin":
                change["sector_min_mm"][0] = 0
            if key == "bad time":
                del change["openings_by_frame_mm"]["25"]
            if key == "wrong basis":
                copy["cuts"]["original"]["Lead.R"]["sector_min_mm"][1] += 5.0
            with self.assertRaises((ValueError, AssertionError), msg=key):
                check(copy)


if __name__ == "__main__":
    unittest.main()
