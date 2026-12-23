"""Check the lyric clock, two-line layout and decoded-image verifier."""

from pathlib import Path
import subprocess
import sys
import unittest

import numpy as np

from burn_lyrics import WORDS, check_lines, samples, subtitle_rows, typeset


class Lyrics(unittest.TestCase):
    def test_screening_after_lyrics(self):
        # Use a fresh interpreter to avoid a cached module masking collisions.
        here = Path(__file__).resolve().parent
        result = subprocess.check_output(
            [
                sys.executable,
                "-c",
                "import burn_lyrics, screening, compare\nprint(compare.__file__)",
            ],
            cwd=here,
            text=True,
        )
        self.assertEqual(Path(result.strip()).resolve(), here / "compare.py")

    def test_score(self):
        rows = subtitle_rows(WORDS)
        ass, windows = typeset(rows)
        self.assertEqual(len(windows), 57)
        self.assertEqual(ass.count("Dialogue: "), 114)
        self.assertEqual(windows[0], (89, 149))
        self.assertEqual(windows[-1], (4568, 4635))
        self.assertEqual(sum(b - a for a, b in windows), 3545)
        for _, ja, zh in rows:
            self.assertIn("}" + ja + "\n", ass)
            self.assertIn("}" + zh + "\n", ass)

    def test_boundaries(self):
        _, windows = typeset(
            [
                ("00:00:00,010 --> 00:00:00,250", "A", "B"),
                ("00:00:00,250 --> 00:00:00,560", "C", "D"),
            ]
        )
        self.assertEqual(windows, [(1, 7), (7, 14)])
        self.assertEqual(samples(windows)[1], {0, 14})

    def test_bad_input(self):
        valid = ("00:00:00,000 --> 00:00:01,000", "A", "B")
        for rows in (
            [valid, valid],
            [valid[:-1]],
            [(valid[0], "{A}", "B")],
            [("00:00:00,001 --> 00:00:00,990", "A", "B")],
        ):
            with self.assertRaises(ValueError):
                typeset(rows)

    def test_detect_missing_translation(self):
        windows = [(1, 4)]
        screen = np.zeros((5, 116, 1280), np.uint8)
        screen[1:4, 22:41, 350:920] = 240
        screen[1:4, 71:100, 350:920] = 223
        reference = np.concatenate((np.zeros_like(screen), screen), axis=2)
        self.assertEqual(check_lines(reference, screen, windows)["cue_frames"], 3)
        screen[2, 65:] = 0
        with self.assertRaisesRegex(ValueError, "illegible lyric"):
            check_lines(reference, screen, windows)


if __name__ == "__main__":
    unittest.main()
