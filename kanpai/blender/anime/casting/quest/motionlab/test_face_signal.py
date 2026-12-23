"""No GNM installation, checkpoints, GPU or shot renders required."""

import csv
import json
from pathlib import Path
import unittest

import numpy as np

from face_probe import box, SOURCES, SUBJECTS, TESTS
from face_movie import schedule, position, LEFT, RIGHT
from face_signal import anchors, fit, ratios, read_controls, score, windows, CHECKS


class FaceSignal(unittest.TestCase):
    def test_anchor_rounding(self):
        vertices = np.eye(3)
        ids = np.array([[[0, 0.333], [1, 0.333], [2, 0.333]]])
        np.testing.assert_allclose(anchors(vertices, ids), np.full((1, 3), 1 / 3))

    def test_box_uses_an_explicit_cut(self):
        self.assertGreater(box(48)[0] - box(49)[0], 400)
        for variant in TESTS:
            for start, stop in SOURCES.values():
                for frame in range(start, stop + 1):
                    x, y, w = box(frame, variant)
                    self.assertTrue(0 <= x < x + w <= 1280 and 0 <= y < y + w <= 720)
        with self.assertRaises(ValueError):
            box(105)

    def test_rolled_head(self):
        points = np.zeros((1, 68, 2))
        for ids in (36, 42):
            points[:, ids : ids + 6] = [[0, 0], [2, -1], [8, -1], [10, 0], [8, 2], [2, 2]]
        points[:, 60:68] = [[0, 0], [3, -2], [5, -2], [7, -2], [10, 0], [7, 3], [5, 3], [3, 3]]
        expected = [[0.3, 0.3, 0.5]]
        np.testing.assert_allclose(ratios(points), expected)
        np.testing.assert_allclose(
            ratios(points @ np.array([[3, 4], [-4, 3]]) + [12, 78]), expected
        )
        with self.assertRaises(ValueError):
            ratios(np.zeros_like(points))

    def test_two_eye_anchors_and_filter(self):
        spans = np.array(
            [[0.35, 0.35, 0.15], [0.35, 0.35, 0.15], [0.2, 0.2, 0.35], [0.2, 0.2, 0.35]]
        )
        labels = np.array([[0.0, 0.15], [0.0, 0.15], [1.0, 0.75], [1.0, 0.75]])
        c = fit(spans, labels)
        raw, read = read_controls(spans, c, 0.28)
        self.assertTrue(np.all(raw < 0.7))
        np.testing.assert_allclose(read, labels, atol=1e-7)
        _, filtered = read_controls(spans[[1, 2, 1]], c, 0.28)
        np.testing.assert_allclose(filtered[:, 0], 0)
        with self.assertRaises(ValueError):
            fit(spans, labels * 0.3)

    def test_camera_windows(self):
        self.assertEqual(windows([True, True, False, True], 109), [[109, 110], [112, 112]])
        ref = np.array([[0.7, 0.15], [0.0, 0.39], [1.0, 0.65], [0.0, 0.3]])
        got = ref.copy()
        got[2, 0] = 0.6999
        got[3, 0] = 0.9
        result = score(109, ref, np.zeros(4), got, np.column_stack([ref, ref[:, 1]]))
        self.assertEqual([result["hits"], result["extra"], result["missed"]], [1, [112], [111]])

    def test_published_study(self):
        study = json.loads(Path(__file__).with_name("face-check.json").read_text())
        self.assertEqual(study["model_sha256"], CHECKS)
        self.assertEqual(set(study["results"]), set(TESTS))
        self.assertEqual(study["calibration"]["closed_frames"], 4)
        for name, rows in study["results"].items():
            self.assertEqual(set(rows), set(SUBJECTS))
            self.assertEqual(sum(x["frames"] for x in rows.values()), 211)
            self.assertEqual(sum(x["hits"] + len(x["missed"]) for x in rows.values()), 39)
            for who, row in rows.items():

                def expand(key):
                    return set(f for a, b in row[key] for f in range(a, b + 1))

                truth = expand("target")
                guess = expand("predicted")
                self.assertEqual(row["hits"], len(truth & guess))
                self.assertEqual(row["missed"], sorted(truth - guess))
                self.assertEqual(row["extra"], sorted(guess - truth))
                self.assertEqual(row["first"], SUBJECTS[who][1])
        main = study["results"]["main"]
        self.assertEqual(sum(x["hits"] for x in main.values()), 38)
        self.assertEqual(sum(len(x["extra"]) for x in main.values()), 6)
        self.assertEqual(main["Bob"]["missed"], [41])

    def test_charts_and_exported_controls(self):
        root = Path(__file__).parent
        study = json.loads((root / "face-check.json").read_text())
        with (root / "face-series.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 211)
        order = schedule()
        self.assertEqual(len(order), 304)
        self.assertEqual([(r["actor"], int(r["frame"]), 1) for r in rows], order[:211])
        for i in range(211, len(order), 3):
            self.assertEqual(order[i : i + 3], [order[i]] * 3)
        for name, (_, first, last) in SUBJECTS.items():
            data = [r for r in rows if r["actor"] == name]
            self.assertEqual((position(name, first), position(name, last)), (LEFT, RIGHT))
            ref = np.array(
                [[float(r[k]) for k in ("blink_authored", "jaw_authored")] for r in data]
            )
            guess = np.array(
                [[float(r[k]) for k in ("blink_calibrated", "jaw_calibrated")] for r in data]
            )
            spans = np.array(
                [[float(r[k]) for k in ("eyelid_ratio", "eyelid_ratio", "lip_ratio")] for r in data]
            )
            raw, read = read_controls(
                spans, study["calibration"], study["mapping_check"]["neutral_eye_ratio"]
            )
            np.testing.assert_allclose(guess, read, atol=1e-7)
            np.testing.assert_allclose(raw, [float(r["blink_neutral"]) for r in data], atol=1e-7)
            self.assertEqual(score(first, ref, raw, read, spans), study["results"]["main"][name])
