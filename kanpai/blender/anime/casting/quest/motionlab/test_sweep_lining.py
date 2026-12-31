"""Exercise the gathered sleeves with the camera turned, arms closing and palms meeting."""

from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

import numpy as np

import sweep_stage
import sweep_sleeve as sleeve
import sweep_coverage as movie
import sweep_lining as lining
import sweep_lining_check as check
from score import LENGTH
from sweep_sections import source_time


def clean_records():
    scans = []
    takes = {}
    for k, people in lining.CUTS.items():
        n = LENGTH[k]
        samples = n + 11
        takes[k] = dict(
            lining_ticks=list(range(74 if k == "11" else 1, n + 1)),
            settings=[{"elbow_backing": lining.REVISION}],
        )
        for who in people:
            rows = [
                dict(
                    tick=i,
                    source_time=round(source_time(i, samples, n), 6),
                    layers={s: [0, 0, 0] for s in (".L", ".R")},
                )
                for i in range(1, n + 1)
            ]
            scans.append(
                dict(shot=k, actor=who, frames=n, samples=samples, original_fit=False, results=rows)
            )
    return takes, scans


def trial():
    data = {}
    for who in ("Bob", "Pony"):
        for key in ("initial", "fitted"):
            new = key == "fitted"
            tests = {
                i: {side: [int(not new), 0, 0, 0, 0] for side in (".R", ".L")}
                for i in range(74, 117)
            }
            marks = {}
            if who == "Bob":
                masks = np.zeros((720, 1280, 2), dtype=np.uint8)
                for tick, (x, y, r, b) in check.MARKS.items():
                    masks[y:b, x:r, 1] = check.SHELL if new else check.FACING
                    marks[tick] = check.swatch(masks, tick)
            data[who, key] = dict(who=who, start=74, end=116, tests=tests, marks=marks)
    return data


class Turn(unittest.TestCase):
    def test_elbow_only(self):
        h = np.linspace(0.0, 2.0, 201)
        ease = lining.allowance(h)
        np.testing.assert_allclose(ease, ease[::-1])
        np.testing.assert_allclose(ease[[0, 74, 126, 200]], 0.006)
        np.testing.assert_allclose(ease[[87, 100, 113]], 0.00075)
        self.assertTrue(np.all(np.diff(ease[:101]) <= 0))
        self.assertTrue(np.all(ease >= 0.00075 - 1e-12))

    def test_relief_ends_above_elbow(self):
        z = np.array([-0.04, 0.015, 0.11, 0.20, 0.31])
        v = np.column_stack([np.full_like(z, 0.025), np.zeros_like(z), z])
        start = np.array([0.4, -0.03, 0.95])
        response = sleeve.shoulder_return(start + v, start, start + [0, 0, 0.23])
        np.testing.assert_allclose(response[[0, 2, 3, 4]], 0, atol=1e-12)
        np.testing.assert_allclose(response[1], np.array([0.008 - 0.18 * 0.025, -0.005, -0.016]))
        np.testing.assert_allclose(
            sleeve.return_load(np.array([0.0, 0.605, 0.644, 0.683, 0.92])), [0, 0, 0.5, 1, 1]
        )

    def test_require_both_actors_when_their_sleeves_are_used(self):
        bob = SimpleNamespace(elbow_backing=lining.REVISION)
        lining.confirm({"Bob": bob, "Pony": bob}, "11")
        lining.confirm({"Pony": bob}, "17")
        with self.assertRaises(ValueError):
            lining.confirm({"Bob": bob, "Pony": SimpleNamespace(elbow_backing="old")}, "11")
        with self.assertRaises(ValueError):
            lining.confirm({"Bob": bob}, "17")

    def test_every_frame_and_each_side(self):
        data = trial()
        for key in ("initial", "fitted"):
            for mutate in (
                lambda d: d["tests"].pop(97),
                lambda d: d["tests"][97].pop(".R"),
                lambda d: d["tests"][97][".L"].pop(),
                lambda d: d.update(who="Bob"),
                lambda d: d.update(start=76),
            ):
                records = deepcopy(data)
                mutate(records["Pony", key])
                with self.assertRaises(ValueError):
                    check.summary(records)

    def test_cannot_move_the_crop_or_relabel_the_cuff(self):
        good = json.loads(json.dumps(check.summary(trial())))
        lining.reverse(good)
        for case in ("empty", "shifted", "outside", "underneath"):
            report = deepcopy(good)
            d = report["shots"]["Bob"]
            old = d["initial"]["marks"]["96"]
            new = d["fitted"]["marks"]["96"]
            if case == "empty":
                old["lining"] = 0
            if case == "shifted":
                old["xyxy"] = new["xyxy"] = [0, 0, 12, 9]
            if case == "outside":
                new["shell"] -= 1
            if case == "underneath":
                new["lining"] = 1
            with self.assertRaises(ValueError):
                lining.reverse(report)
        with self.assertRaises(ValueError):
            check.swatch(np.zeros((20, 20, 2)), 105)

    def test_each_reverse_crossing_fails_the_review(self):
        good = json.loads(json.dumps(check.summary(trial())))
        for key in lining.MEASUREMENTS:
            report = deepcopy(good)
            report["shots"]["Pony"]["fitted"][".L"][key] = dict(frames=1, pairs=1)
            with self.assertRaises(ValueError):
                lining.reverse(report)

    def test_clock_side_identity_and_signed_counts(self):
        takes, rows = clean_records()
        for mutate in (
            lambda r: r.pop(2),
            lambda r: r.append(r[0]),
            lambda r: r[0].update(actor="Senior"),
            lambda r: r[1].update(original_fit=True),
            lambda r: r[0]["results"][10].update(source_time=11.0),
            lambda r: r[0]["results"].pop(),
            lambda r: r[0]["results"][12]["layers"].pop(".L"),
            lambda r: r[0]["results"][11]["layers"][".R"].__setitem__(1, -1),
        ):
            wrong = deepcopy(rows)
            mutate(wrong)
            with self.assertRaises(ValueError):
                lining.inventory(wrong)

    def test_missing_ticks_and_an_overlap_on_the_final_frame(self):
        takes, rows = clean_records()
        result = json.loads(json.dumps(check.summary(trial())))
        result["all_sleeves"] = lining.inventory(rows)
        self.assertIn("1,757", lining.require(takes, result))
        for k in takes:
            wrong = deepcopy(takes)
            wrong[k]["lining_ticks"].pop(0)
            with self.assertRaises(ValueError):
                lining.require(wrong, result)
            wrong = deepcopy(takes)
            wrong[k]["settings"][0]["elbow_backing"] = "older"
            with self.assertRaises(ValueError):
                lining.require(wrong, result)
        rows[-1]["results"][-1]["layers"][".L"][0] = 1
        result["all_sleeves"] = lining.inventory(rows)
        self.assertEqual(result["all_sleeves"]["29a"]["Pony"]["review"][0][0], 174)
        with self.assertRaises(ValueError):
            lining.require(takes, result)


class Deliverables(unittest.TestCase):
    def test_published_checks_use_both_sleeves(self):
        path = Path(__file__).with_name("kanpai-sweep-lining.json")
        takes, _ = clean_records()
        lining.require(takes, json.loads(path.read_bytes()))

    def test_added_facing_and_all_five_contact_beats(self):
        path = Path(__file__).with_name("kanpai-sweep-hands.json")
        proof = json.loads(path.read_bytes())
        self.assertIn("7,440", movie.high_fives(proof))
        for alter in (
            lambda row: row.update(pairs=2480),
            lambda row: row["surfaces"]["Pony"].pop(),
            lambda row: row["contact_frame_upper_bound_mm"].pop("105"),
            lambda row: row["contact_frame_upper_bound_mm"].update({"105": float("nan")}),
            lambda row: row["contact_frame_upper_bound_mm"].update({"105": 1.01}),
            lambda row: row["intersections"].append({"frame": 2}),
        ):
            candidate = deepcopy(proof)
            alter(candidate["20"]["Pony-Senior"])
            with self.assertRaises(ValueError):
                movie.high_fives(candidate)


if __name__ == "__main__":
    unittest.main()
