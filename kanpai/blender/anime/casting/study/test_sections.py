"""Local tests for the section handoff. No Modal credentials or billable calls."""

from decimal import Decimal
import hashlib
import inspect
import io
import json
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import unittest
import zipfile
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import modal_five
import modal_sections as snow
from office_gpu import Ahead
import sections_report
import matched


class Handoff(unittest.TestCase):
    def test_transfer(self):
        # Two messages over one pipe. Intentionally lose a part of the first.
        key = secrets.token_hex(32).encode("ascii")
        body = "\n\n".join(map(inspect.getsource, (snow.protect, snow.send_output)))
        body += """
import sys
password = sys.stdin.buffer.read(64)
for size in (4081, 1537):
    send_output(b'k' * size, password)
"""
        with subprocess.Popen(
            [sys.executable, "-u", "-c", body], stdin=subprocess.PIPE, stdout=subprocess.PIPE
        ) as p:
            try:
                pipe = SimpleNamespace(
                    stdin=SimpleNamespace(write=p.stdin.write, drain=p.stdin.flush),
                    stdout=(line.decode("ascii") for line in p.stdout),
                )
                records = []
                sizes = []

                def accept(sealed, receipt):
                    data = snow.protect(sealed, key, decode=True)
                    self.assertEqual(hashlib.sha256(data).hexdigest(), receipt)
                    self.assertEqual(data, b"k" * len(data))
                    sizes.append(len(data))

                p.stdin.write(key)
                p.stdin.flush()
                self.assertEqual(snow.receive(pipe, records.append, True, accept=accept), (b"", None))
                self.assertEqual(p.wait(timeout=3), 0)
                self.assertEqual(sizes, [4081, 1537])
                self.assertEqual(sum(r.get("missing", 0) for r in records), 1)
            finally:
                if p.poll() is None:
                    p.terminate()

    def test_five_roundtrip(self):
        # The original clip uses one message. Keep that contract as well.
        password = secrets.token_hex(32).encode("ascii")
        payload = secrets.token_bytes(1681)
        entry = "\n\n".join(map(inspect.getsource, (snow.protect, snow.send_output, modal_five.worker)))
        with subprocess.Popen(
            [sys.executable, "-u", "-c", entry + f"\nworker(0,{len(payload)})"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        ) as p:
            try:
                pipe = SimpleNamespace(
                    stdin=SimpleNamespace(write=p.stdin.write, drain=p.stdin.flush),
                    stdout=(line.decode("ascii") for line in p.stdout),
                )
                p.stdin.write(password + payload)
                p.stdin.flush()
                records = []
                data, digest = snow.receive(pipe, records.append)
                self.assertEqual(p.wait(timeout=3), 0)
                self.assertEqual(records[0]["echo"], 2 * len(payload))
                self.assertEqual(snow.protect(data, password, decode=True), payload * 2)
                self.assertEqual(hashlib.sha256(payload * 2).hexdigest(), digest)
            finally:
                if p.poll() is None:
                    p.terminate()

    def test_encoding(self):
        frames = range(37, 40)
        with (
            tempfile.TemporaryDirectory() as root,
            patch.object(snow.deliver, "take_inputs", return_value={"scene": "test-pattern"}),
        ):
            work = Path(root)
            folder = work / "37"
            folder.mkdir()
            subprocess.run(
                snow.deliver.FF
                + [
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc2=duration=0.12:size=1280x720:rate=25",
                    "-threads",
                    "1",
                    "-start_number",
                    "37",
                    str(folder / "30b-%03d.png"),
                ],
                check=True,
            )
            config = dict(
                shot="30b",
                first=37,
                last=39,
                width=1280,
                preview=False,
                spp=23,
                crf=16.3,
                bitrate=5150,
                shutter=119.0,
                source=snow.deliver.render_sources(),
                inputs=snow.deliver.take_inputs(work, "30b"),
            )
            rows = [
                dict(
                    frame=dict(shot="30b", edit=i, w=1280, h=720, spp=23, shutter=119),
                    hair={"Lead": {"audit_pairs": 1}},
                )
                for i in frames
            ]
            info = dict(
                config=config,
                frames=rows,
                backend=dict(adapter=snow.deliver.digest(snow.D / "snow_gpu.py")),
            )
            (folder / "info.json").write_text(json.dumps(info))
            payload = snow.pack_part(work, 37)
            with self.assertRaises(ValueError):
                snow.install(work, payload, range(1, 4), "30b")
            with zipfile.ZipFile(io.BytesIO(payload)) as z:
                broken = io.BytesIO()
                with zipfile.ZipFile(broken, "w") as bad:
                    bad.writestr("info.json", z.read("info.json"))
                    bad.writestr("picture.mp4", z.read("picture.mp4")[:-1])
                with self.assertRaises(ValueError):
                    snow.install(work, broken.getvalue(), frames, "30b")
                backwards = io.BytesIO()
                with zipfile.ZipFile(backwards, "w") as bad:
                    reordered = json.loads(z.read("info.json"))
                    reordered["frames"].reverse()
                    bad.writestr("info.json", json.dumps(reordered))
                    bad.writestr("picture.mp4", z.read("picture.mp4"))
                with self.assertRaisesRegex(ValueError, "Wrong edit order"):
                    snow.install(work, backwards.getvalue(), frames, "30b")
            record = snow.install(work, payload, frames, "30b")
            self.assertEqual(record["saved"], "30b-037-039")
            with self.assertRaises(FileExistsError):
                snow.install(work, payload, frames, "30b")

    def test_mismatched_hair(self):
        with (
            tempfile.TemporaryDirectory() as root,
            patch.object(snow.deliver, "take_inputs", return_value={"scene": "office"}),
        ):
            work = Path(root)
            raw = b"not encoded"
            cfg = dict(
                shot="19",
                first=1,
                last=1,
                width=1280,
                preview=False,
                spp=18,
                crf=16.3,
                bitrate=5150,
                shutter=100.0,
                source=snow.deliver.render_sources(),
                inputs=snow.deliver.take_inputs(work, "19"),
            )
            meta = dict(
                config=cfg,
                sha256=hashlib.sha256(raw).hexdigest(),
                backend=dict(
                    adapter=snow.deliver.digest(snow.D / "office_gpu.py"),
                    compositor=snow.deliver.digest(snow.D / "snow_gpu.py"),
                ),
                frames=[
                    dict(
                        frame=dict(shot="19", edit=1, w=1280, h=720, spp=18, shutter=100.0),
                        hair={"Lead": {"audit_pairs": 1}},
                    )
                ],
            )
            data = io.BytesIO()
            with zipfile.ZipFile(data, "w") as z:
                z.writestr("info.json", json.dumps(meta))
                z.writestr("picture.mp4", raw)
            with self.assertRaisesRegex(ValueError, "Missing hair log"):
                snow.install(work, data.getvalue(), range(1, 2), "19")
            self.assertFalse((work / "parts").exists())

    def test_lookahead(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading

        main = threading.get_ident()

        class Actor:
            def __init__(self):
                self.ready = None
                self.installed = []
                self.workers = set()

            def prepare(self, tick):
                if self.ready is not None:
                    raise RuntimeError("Reused scratch space before copying coordinates")
                self.ready = tick
                self.workers.add(threading.get_ident())
                return tick

            def pose(self, tick):
                if tick != self.ready:
                    raise ValueError("Sample doesn't match rendered exposure")
                self.installed.append(tick)
                self.ready = None

        class Company:
            def __init__(self):
                self.s = SimpleNamespace(frame_end=118)
                self.F = 116
                self.hair = [Actor() for i in range(5)]
                self.worker = ThreadPoolExecutor(max_workers=4)

            def goto(self, j):
                t = 1.0 + (j - 1.0) * self.s.frame_end / self.F
                jobs = [self.worker.submit(a.prepare, t) for a in self.hair]
                for a, future in zip(self.hair, jobs):
                    a.pose(future.result())
                return t

        for edits in (list(range(1, 117)), [1, 3, 6, 54, 90, 116], [35]):
            stage = Company()
            try:
                queue = Ahead(stage, edits)
                frames = [stage.goto(j) for j in edits]
                self.assertFalse(queue.queue)
                for actor in stage.hair:
                    self.assertEqual(actor.installed, frames)
                    self.assertNotIn(main, actor.workers)
            finally:
                stage.worker.shutdown(wait=True)

    def test_compute_limit(self):
        self.assertEqual(snow.compute_bound("L4", 6, 24, 2700), Decimal("1.627020"))
        self.assertEqual(snow.compute_bound("L4", 5, 20, 2500), Decimal("1.341250"))
        self.assertEqual(snow.compute_bound("L40S", 6, 24, 1), Decimal("0.00094960"))
        with patch.object(snow, "package") as pack, patch.object(snow.modal, "App") as app:
            argv = ["modal_sections.py", ".", "--render", "never.jsonl", "--max-compute-usd"]
            for amount in ("1.0", "NaN", "Infinity", "-1"):
                with (
                    patch.object(sys, "argv", argv + [amount]),
                    patch.object(sys, "stderr", io.StringIO()),
                    patch.object(sys, "stdout", io.StringIO()),
                ):
                    with self.assertRaises(SystemExit) as error:
                        snow.main()
                    self.assertEqual(error.exception.code, 2)
            pack.assert_not_called()
            app.assert_not_called()

    def test_early_close(self):
        # Two more exposures finished during transfer. They must not be
        # counted as delivered, included in speedups or exported as footage.
        rows = [
            dict(starts=[1, 39], app_id="private-app"),
            dict(timeout=900, sandbox_id="private-worker"),
            dict(payload="scene"),
            dict(uploaded=4096),
            dict(device="NVIDIA L4", backend="CUDA", version="4.3.2"),
            *[dict(frame=j, seconds=12, pose=1) for j in range(1, 39)],
            dict(block=1, last=38, elapsed=490),
            dict(encoding=1),
            dict(frame=39, seconds=12, pose=1),
            dict(frame=40, seconds=12, pose=1),
            dict(delivered="receipt"),
            dict(saved="19-001-038", bytes=10, sha256="hash"),
            dict(client_closed=True),
        ]
        with tempfile.TemporaryDirectory() as root:
            log = Path(root) / "office.jsonl"

            def read():
                log.write_text("\n".join(json.dumps(dict(r, wall_s=j)) for j, r in enumerate(rows)))
                return sections_report.receipt(log)

            shot, stats, done, costs = read()
            self.assertEqual(shot, "19")
            self.assertEqual(list(done), ["19-001-038"])
            self.assertEqual((stats["delivered_frames"], len(costs)), (38, 40))
            self.assertEqual(stats["extra_rendered_edits"], [39, 40])
            self.assertFalse(stats["completed_request"])
            self.assertNotIn("private-", json.dumps(stats))
            rows[-1]["job_s"] = 520
            with self.assertRaises(AssertionError):
                read()
            del rows[-1]["job_s"]
            rows[6]["frame"] = 1
            with self.assertRaises(AssertionError):
                read()
            rows[6]["frame"] = 2
            rows[-2]["saved"] = "19-039-077"
            with self.assertRaises(AssertionError):
                read()

    def test_partial_camera(self):
        self.assertEqual(list(snow.sections("19")), [1, 39, 78, 97])
        self.assertEqual(matched.groups("19", set(range(1, 39))), [(15, 28), (34, 10)])
        self.assertEqual(matched.groups("19", set(range(97, 117))), [(107, 20)])
        self.assertEqual(
            matched.groups("30b", set(range(1, 146))),
            [(33, 65), (85, 39), (125, 41)],
        )

    def test_plan(self):
        self.assertEqual([i for f in snow.sections("19").values() for i in f], list(range(1, 117)))
        self.assertEqual([i for f in snow.sections("30b").values() for i in f], list(range(1, 146)))
        body = "\n\n".join(
            map(
                inspect.getsource, (snow.protect, snow.send_output, snow.pack_part, snow.section_worker)
            )
        )
        compile(body, "remote", "exec")


if __name__ == "__main__":
    unittest.main()
