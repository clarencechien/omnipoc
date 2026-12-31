"""Check lyric staging on the final picture, including silent chapter edges."""

import unittest

from burn_lyrics import WORDS, typeset
from cut_motion import BOUNDS, FPS, LENGTH, lyrics_for_edit, subtitle_rows
from sweep_coverage import check_take
from sweep_edit import caption_layout


class PlatformTitles(unittest.TestCase):
    def test_only_the_two_platform_cues_move(self):
        rows = subtitle_rows(WORDS)
        for shot in BOUNDS:
            lyrics = lyrics_for_edit([shot], rows)
            original, old_windows = typeset(lyrics)
            x, clear_left = caption_layout(shot)
            actual, windows = typeset(lyrics, center_x=x)
            self.assertEqual(old_windows, windows)
            if shot == "22":
                self.assertEqual(windows, [(5, 55), (63, 107)])
                self.assertEqual((x, clear_left), (956, 704))
                self.assertEqual(actual.count(r"\pos(956,621)"), 2)
                self.assertEqual(actual.count(r"\pos(956,666)"), 2)
                self.assertEqual(actual.replace(r"\pos(956,", r"\pos(640,"), original)
            else:
                self.assertEqual((x, clear_left), (640, 60))
                self.assertEqual(actual, original)

    def test_bad_anchor_cannot_change_ass(self):
        for x in [0, 59, 1221, 1280, 956.5, "640,1)"]:
            with self.assertRaises(ValueError):
                typeset([], center_x=x)

    def test_reject_the_unshifted_receipt(self):
        n = LENGTH["22"]
        take = dict(
            shot="22",
            start=BOUNDS["22"][0],
            count=n,
            device="cpu",
            geometry=[1280, 720],
            fps=FPS,
            sha256="source",
            first_fitting_ticks=[],
            lines=dict(all_frames=n),
            sources=[dict(lo=1, hi=n)],
        )
        for overrides in [{}, dict(center_x=640, clear_left=60), dict(center_x=956, clear_left=60)]:
            take["lines"].update(overrides)
            with self.assertRaisesRegex(ValueError, "runner"):
                check_take("22", take, "source")
        take["lines"].update(center_x=956, clear_left=704)
        check_take("22", take, "source")
