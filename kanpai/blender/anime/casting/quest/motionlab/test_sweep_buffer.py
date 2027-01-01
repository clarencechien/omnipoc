"""Checks of the optional local buffer. No external services."""

import hashlib
import json
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest

import sweep_buffer as buffer


class LocalPrints(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.root = self.tmp / "print"
        self.root.mkdir(mode=0o700)
        self.data = b"ancillary print data" * 11687
        self.pic = self.tmp / "21-001-029.mp4"
        self.pic.write_bytes(self.data)
        self.dest = self.root / self.pic.name
        self.info = dict(
            id=self.pic.stem,
            shot="21",
            bytes=len(self.data),
            sha256=hashlib.sha256(self.data).hexdigest(),
        )

    def test_missing_or_full_buffer_persists_on_disk(self):
        self.assertIsNone(buffer.inspect_existing(self.dest, self.fail))
        buffer.publish(self.pic, self.dest, self.info)
        self.assertEqual(self.data, self.dest.read_bytes())
        self.assertEqual(json.loads(self.dest.with_suffix(".json").read_text()), self.info)
        self.assertEqual(buffer.inspect_existing(self.dest, Path.read_bytes), self.data)
        with self.assertRaises(FileExistsError):
            buffer.publish(self.pic, self.dest, self.info)

    def test_incomplete_or_damaged_batch_cannot_be_staged(self):
        p = self.dest.with_suffix(".json")
        p.write_text(json.dumps(self.info))
        with self.assertRaises(ValueError):
            buffer.stage(self.root, self.tmp / "missing")
        self.dest.write_bytes(self.data[::-1])
        with self.assertRaises(ValueError):
            buffer.stage(self.root, self.tmp / "corrupt")
        self.assertFalse((self.tmp / "corrupt" / self.pic.name).exists())

    def test_receipts_and_retake_priority_survive_staging_only_one_shot(self):
        # A shot may have a base, one adjustment and an insert on top of it.
        # Keep the hierarchy intact for sweep_edit to resolve, including when
        # the two render passes have identical span names on purpose.
        extra = self.tmp / "native"
        extra.mkdir()
        for i, sub in enumerate(buffer.PATHS):
            folder = self.root / sub
            folder.mkdir(parents=True, exist_ok=True)
            pic = self.tmp / f"pass-{i}.mp4"
            pic.write_bytes(self.data + bytes([i]))
            info = dict(
                self.info,
                bytes=pic.stat().st_size,
                sha256=hashlib.sha256(pic.read_bytes()).hexdigest(),
            )
            buffer.publish(pic, folder / self.pic.name, info)
        buffer.publish(self.pic, extra / self.pic.name, self.info)
        (extra / "04-001-029.json").write_text("{}")
        dest = self.tmp / "selected"
        buffer.stage(self.root, dest, extra, ["21"])
        self.assertEqual(len(list(dest.rglob("*.mp4"))), 3)
        for i, sub in enumerate(buffer.PATHS):
            path = dest / sub / self.pic.name
            self.assertEqual(path.read_bytes(), self.data + bytes([i]))
        with self.assertRaises(FileExistsError):
            buffer.stage(self.root, dest, extra, ["21"])

    def test_whole_retake_cannot_inherit_old_inserts(self):
        for sub in buffer.PATHS:
            folder = self.root / sub
            folder.mkdir(exist_ok=True, parents=True)
            buffer.publish(self.pic, folder / self.pic.name, self.info)
        newer = self.tmp / "revision"
        newer.mkdir(mode=0o700)

        def put(first, last):
            name = f"21-{first:03}-{last:03}"
            buffer.publish(
                self.pic, newer / (name + ".mp4"), dict(self.info, id=name, lo=first, hi=last)
            )

        put(1, 98)
        dest = self.tmp / "final"
        with self.assertRaises(ValueError):
            buffer.stage(self.root, dest, retakes=newer, replace=["21"])
        self.assertFalse(dest.exists())
        put(99, 225)
        buffer.stage(self.root, dest, retakes=newer, replace=["21"])
        self.assertEqual(
            sorted(p.name for p in dest.rglob("*.mp4")), ["21-001-098.mp4", "21-099-225.mp4"]
        )
        put(56, 66)
        with self.assertRaises(ValueError):
            buffer.full_take(newer, "21", 225)
        with self.assertRaises(ValueError):
            buffer.stage(self.root, self.tmp / "empty", replace=["21"])

    def test_unknown_receipt_and_unsafe_channel_rejected(self):
        receipt = self.dest.with_suffix(".json")
        receipt.write_text(json.dumps(dict(self.info, shot="25")))
        self.dest.write_bytes(self.data)
        with self.assertRaisesRegex(ValueError, "Wrong receipt"):
            buffer.restore(receipt, self.tmp / "staged")
        if sys.platform.startswith("linux"):
            (self.root / buffer.CHANNEL).write_bytes(b"ordinary file")
            with self.assertRaises(PermissionError):
                buffer.request(self.root, self.info["sha256"])

    @unittest.skipUnless(sys.platform.startswith("linux"), "Local print pipes require Linux")
    def test_two_writers_round_trip_and_an_exhausted_buffer(self):
        extra = self.tmp / "native"
        extra.mkdir(mode=0o700)
        with subprocess.Popen(
            [
                sys.executable,
                "-u",
                str(Path(buffer.__file__)),
                "hold",
                str(self.root),
                str(extra),
                "--mib",
                "1",
            ],
            stdout=subprocess.PIPE,
            text=True,
        ) as child:
            try:
                self.assertTrue(child.stdout.readline().startswith("READY 2"))
                buffer.publish(self.pic, self.dest, self.info)
                self.assertFalse(self.dest.exists())
                doc = json.loads(self.dest.with_suffix(".json").read_text())
                self.assertEqual(doc["scratch"], "ram-v1")
                self.assertEqual(buffer.inspect_existing(self.dest, Path.read_bytes), self.data)
                self.assertEqual(buffer.request(extra, self.info["sha256"]), self.data)
                with self.assertRaises(ValueError):
                    buffer.request(self.root, "c" * 64)
                big = self.tmp / "27-210-222.mp4"
                big.write_bytes(b"B" * 1000000)
                large = dict(
                    id=big.stem,
                    shot="27",
                    bytes=big.stat().st_size,
                    sha256=hashlib.sha256(big.read_bytes()).hexdigest(),
                )
                buffer.publish(big, extra / big.name, large)
                self.assertEqual((extra / big.name).read_bytes(), big.read_bytes())
                out = self.tmp / "out"
                buffer.stage(self.root, out, extra)
                self.assertEqual((out / self.pic.name).read_bytes(), self.data)
                self.assertEqual((out / big.name).read_bytes(), big.read_bytes())
                self.assertEqual(
                    json.loads((out / self.pic.name).with_suffix(".json").read_text()), self.info
                )
                self.root.chmod(0o755)
                with self.assertRaises(PermissionError):
                    buffer.request(self.root, self.info["sha256"])
                self.root.chmod(0o700)
            finally:
                if child.poll() is None:
                    child.send_signal(signal.SIGINT)
                    child.wait(timeout=10)
        self.assertEqual(child.returncode, 0)
        with self.assertRaises(OSError):
            buffer.inspect_existing(self.dest, Path.read_bytes)
        buffer.publish(self.pic, extra / self.pic.name, self.info)
        self.assertEqual((extra / self.pic.name).read_bytes(), self.data)
