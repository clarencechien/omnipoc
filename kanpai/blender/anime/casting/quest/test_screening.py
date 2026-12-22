"""Test local screening metadata and packaging without rendering or a network."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from score import BOUNDS, IDS, TOTAL, FPS, NAMES
import screening as s


class Screening(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.movie = root / "screen.mp4"
        self.movie.write_bytes(b"sample")
        self.meta = dict(
            chapters=len(IDS), frames=TOTAL, cues=1, sha256=s.digest(self.movie), soundtrack="audio"
        )
        self.save()
        self.chapters = [(k + " " + name, *BOUNDS[k]) for k, name in zip(IDS, NAMES)]
        self.keys = {a for a, b in BOUNDS.values()}
        self.caption = "字幕</script><script>broken"
        for attr, value in dict(
            sound="audio",
            chapter_list=self.chapters,
            check_picture=self.keys,
            subtitle_rows=[["00:01:01,760 --> 00:01:02,000", self.caption, "測試"]],
            board="data:image/webp;base64,YQ==",
        ).items():
            mock = patch.object(s, attr, return_value=value)
            mock.start()
            self.addCleanup(mock.stop)

    def save(self):
        self.movie.with_suffix(".json").write_text(json.dumps(self.meta))

    def test_gallery_in_movie_order(self):
        info = s.track(self.movie)
        self.assertEqual([shot["id"] for shot in info["shots"]], IDS)
        self.assertEqual(info["frames"], TOTAL)
        self.assertEqual(info["fps"], FPS)
        for clip in info["shots"]:
            self.assertLessEqual(clip["start"], clip["pick"])
            self.assertLess(clip["pick"], clip["end"])
        self.assertEqual(info["lyrics"], [[61760, 62000, self.caption, "測試"]])

    def test_reject_bad_sidecar_and_gaps(self):
        self.movie.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            s.track(self.movie)
        self.movie.write_bytes(b"sample")
        key = self.keys.pop()
        with self.assertRaises(ValueError):
            s.track(self.movie)
        self.keys.add(key)
        self.chapters[0], self.chapters[1] = self.chapters[1], self.chapters[0]
        with self.assertRaises(ValueError):
            s.track(self.movie)

    def test_prefix_and_archive(self):
        del self.chapters[3:]
        self.meta.update(chapters=3, frames=BOUNDS["03"][1])
        self.save()
        dest = self.movie.with_suffix(".html")
        archive = self.movie.with_suffix(".zip")
        s.build(self.movie, dest, archive)
        with ZipFile(archive) as z:
            self.assertEqual(z.namelist(), [dest.name, self.movie.name])
            self.assertEqual(z.read(self.movie.name), self.movie.read_bytes())
            self.assertEqual(z.read(dest.name), dest.read_bytes())
        raw = dest.read_text(encoding="utf-8")
        self.assertNotIn(self.caption, raw)
        encoded = raw.split('id="data" type="application/json">')[1].split("</script>")[0]
        data = json.loads(encoded)
        self.assertEqual(len(data["shots"]), 3)
        self.assertEqual(data["lyrics"][0][2], self.caption)
        with self.assertRaises(ValueError):
            s.build(self.movie, dest, archive)


if __name__ == "__main__":
    unittest.main()
