"""Checks which can also be run before the native frame sets are finished."""

import json
import subprocess
import numpy as np
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import izakaya_edit
import stride_edit
import stride_review
import stride_stage
import stride_departure
from burn_lyrics import samples, HEADER
from cut_motion import BOUNDS, TOTAL


class Captions(unittest.TestCase):
    def test_shot_coordinates(self):
        ass, rows = stride_edit.captions()
        self.assertEqual(len(rows), 2)
        self.assertEqual(ass.count(r"\pos(944,621)"), 2)
        self.assertEqual(ass.count(r"\pos(944,666)"), 2)
        self.assertEqual(sum(b - a for a, b in stride_edit.WINDOWS), 94)
        active, blank = samples(stride_edit.WINDOWS, length=116)
        self.assertEqual(blank, {4, 54, 59, 105})
        self.assertEqual(set(active) - blank, {5, 29, 53, 60, 82, 104})
        self.assertEqual(samples([(0, 2), (2, 4)], length=4)[1], set())
        self.assertEqual(samples([(1, 4)], length=4)[1], {0})

    def test_end_is_instrumental(self):
        self.assertFalse(
            stride_edit.lyrics_for_edit(["30a"], stride_edit.subtitle_rows(stride_edit.WORDS))
        )
        self.assertEqual(BOUNDS["23"], (3051, 3167))
        self.assertEqual(BOUNDS["30a"], (4635, 4707))
        self.assertEqual(TOTAL - stride_departure.COUNT - stride_stage.COUNT, 4752)

    def test_second_angle_marks(self):
        a, b = stride_review.contacts()
        self.assertEqual(len(a["intersecting_frames"]), 10)
        self.assertEqual(b["intersecting_frames"], [])
        gaps = {k: {"gap_mm": [[0.75, 5.1] for _ in range(64)]} for k in ("before", "after")}
        for i in stride_review.LANDINGS:
            gaps["after"]["gap_mm"][i - 1] = [0.75, 0.75]
        with patch.object(stride_review, "require_fonts"):
            ass = stride_review.captions({"pose": gaps})
        self.assertEqual(ass.count("雙腳著地"), 6)
        self.assertEqual(ass.count("鞋子相交"), 10)
        self.assertEqual(ass.count("鞋子分開"), 134)
        self.assertEqual(stride_review.TOTAL, 408)
        self.assertIn("0:00:02.56,0:00:05.44", ass)
        self.assertIn("0:00:05.40,0:00:05.44", ass)

    def test_hair_totals_include_all_five_walkers(self):
        row = dict(seconds=5, frame=1, sha256="mock")
        hair = dict(audit_pairs=101, after=0, peak_after_um=0)
        for tag, n in [("23", 1), ("30a", 5)]:
            row["hair"] = hair if n == 1 else {ch: hair for ch in stride_departure.PLAYERS}
            info = stride_edit.summary({"settings": {"shot": tag}}, [row])
            self.assertEqual(info["hair"]["audit_pairs"], 101 * n)
            self.assertEqual(info["hair"]["actor_frames"], n)


class ComparisonClock(unittest.TestCase):
    def test_mp4_preserves_the_last_hold(self):
        # An edit list can discard the last picture even when the raw graph
        # and packet count are correct. Exercise the production MP4 encoder.
        n = stride_review.COUNT
        with tempfile.TemporaryDirectory() as tmp:
            wd = Path(tmp)
            # A 25 fps ramp, with enough frames to cover either panel.
            inputs = []
            for h in (720, 360):
                path = wd / f"{h}.mp4"
                subprocess.run(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-nostdin",
                        "-filter_threads",
                        "1",
                        "-f",
                        "lavfi",
                        "-i",
                        f"nullsrc=s=16x16:r=25:d={n/25},geq=lum=N*2+25:cb=128:cr=128",
                        "-vf",
                        f"scale=1280:{h}:flags=neighbor,setsar=1,format=yuv420p",
                        "-c:v",
                        "libx264",
                        "-threads",
                        "1",
                        "-preset",
                        "ultrafast",
                        "-crf",
                        "0",
                        "-video_track_timescale",
                        "12800",
                        str(path),
                    ],
                    check=True,
                )
                inputs.append(path)
            movie = wd / "comparison.mp4"
            main, angle = inputs
            stride_review.encode(wd, [main, main, angle] * 2, movie, HEADER)
            pixels = subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-threads",
                    "1",
                    "-i",
                    str(movie),
                    "-vf",
                    "crop=8:8:100:100,extractplanes=y",
                    "-fps_mode",
                    "passthrough",
                    "-threads",
                    "1",
                    "-f",
                    "rawvideo",
                    "-",
                ]
            )
        expected = np.r_[np.arange(stride_review.RIVER), np.arange(n)] * 2 + 25
        signal = np.frombuffer(pixels, dtype=np.uint8).reshape(-1, 64).mean(axis=1)
        np.testing.assert_allclose(signal, expected.repeat(stride_review.REPEAT), rtol=0, atol=1)

    def test_all_three_views_against_frame_number(self):
        # Synthetic luma ramps encode the input frame in each pane. Sample
        # inside all three after the actual concat, retiming and transitions.
        from stride_review import RIVER, COUNT, TOTAL, layout

        args = ["ffmpeg", "-v", "error", "-nostdin", "-filter_complex_threads", "1"]
        expected = []
        for i, n in enumerate([RIVER, RIVER, RIVER, COUNT, COUNT, COUNT]):
            start = 25 + 18 * i
            w, h = (1280, 360) if i % 3 == 2 else (1280, 720)
            args += [
                "-threads",
                "1",
                "-f",
                "lavfi",
                "-i",
                f"nullsrc=s=16x16:r=25:d={n/25},geq=lum=N+{start}:cb=128:cr=128,scale={w}:{h}:flags=neighbor,setsar=1,format=yuv420p",
            ]
            expected.append(np.arange(n) + start)
        graph = (
            layout()
            + ";[result]split=3[a][b][c];[a]crop=8:8:100:100[x];[b]crop=8:8:740:100[y];[c]crop=8:8:100:500[z];[x][y][z]hstack=inputs=3,extractplanes=y[sync]"
        )
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "marks.ass").write_text(HEADER)
            raw = subprocess.check_output(
                args
                + [
                    "-filter_complex",
                    graph,
                    "-map",
                    "[sync]",
                    "-threads",
                    "1",
                    "-f",
                    "rawvideo",
                    "-",
                ],
                cwd=tmp,
            )
        data = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 8, 3, 8)[:, 0, :, 0]
        targets = np.repeat(
            np.concatenate((np.stack(expected[:3], 1), np.stack(expected[3:], 1)), 0), 3, axis=0
        )
        self.assertEqual(data.shape, (TOTAL, 3))
        np.testing.assert_array_equal(data, targets)


class Edit(unittest.TestCase):
    def test_reject_missing_insert_and_chapter(self):
        with self.assertRaisesRegex(ValueError, "No chapters"):
            izakaya_edit.conform_shots(None, {}, None)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "master.mp4"
            meta = json.loads(stride_edit.BASE.with_suffix(".json").read_text())
            base.with_suffix(".json").write_text(json.dumps(meta))

            def check(keys, chapters, expected):
                with (
                    patch.object(
                        izakaya_edit, "digest", side_effect=[meta["sha256"], meta["lyrics_sha256"]]
                    ),
                    patch.object(izakaya_edit, "sound", return_value=meta["soundtrack"]),
                    patch.object(izakaya_edit, "check_picture", return_value=keys),
                    patch.object(izakaya_edit, "chapter_list", return_value=chapters),
                    patch.object(
                        izakaya_edit, "frame_hashes", side_effect=[["ok"] * TOTAL, ["bad"] * 115]
                    ),
                    self.assertRaisesRegex(ValueError, expected),
                ):
                    izakaya_edit.conform_shots(base, {"23": base}, Path(tmp) / "out.mp4")

            real = [("23 River", 3051, 3167)] + [("other", 0, 1)] * 35
            check([3051], real, "seek points")
            check([3051, 3167], [("23 River", 3051, 3168)] + real[1:], "seek points")
            check([3051, 3167], real, "duration")

    def test_wrong_song_or_master(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "bad.mp4"
            dest.write_bytes(b"changed")
            dest.with_suffix(".json").write_bytes(
                stride_edit.BASE.with_suffix(".json").read_bytes()
            )
            with self.assertRaises(ValueError):
                stride_edit.verify_master(dest)

    def test_tampered_clip(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            clip = d / "kanpai-stride-river-lyrics.mp4"
            clip.write_bytes(b"changed")
            clip.with_suffix(".json").write_text(
                json.dumps(dict(source_sha256="source", shot="23", sha256="wrong"))
            )
            (d / "stride-23.json").write_text("{}")
            with patch.object(
                stride_edit, "verify_master", return_value={"sha256": "source"}
            ), self.assertRaisesRegex(ValueError, "Unverified insert"):
                stride_edit.film(d)


if __name__ == "__main__":
    unittest.main()
