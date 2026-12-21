"""Office (19) with one-exposure lookahead for hair contacts.

The Blender thread always installs the current fibre coordinates first. Only
then can the C++ workers reuse their separate scratch areas for the next tick.
The mesh, simulation, camera and light calculations remain in the main renderer.
"""

from concurrent.futures import ThreadPoolExecutor
import functools
import json
from pathlib import Path
import sys
import time


class Ahead:
    """A single outstanding future per actor. No bpy use in background threads."""

    def __init__(self, stage, edits):
        stage.worker.shutdown(wait=True)
        self.pool = ThreadPoolExecutor(max_workers=len(stage.hair))
        self.stage = stage
        self.original = stage.goto
        self.coming = dict(zip(edits, edits[1:]))
        self.queue = {}
        stage.worker = self
        stage.goto = self.goto

    def submit(self, method, tick):
        if method not in self.queue:
            return self.pool.submit(method, tick)
        expected, future = self.queue.pop(method)
        if tick != expected:
            raise ValueError(f"Mismatched hair samples {tick} and {expected}")
        return future

    def goto(self, j):
        now = self.original(j)
        if self.queue:
            raise ValueError("A hair sample was not used")
        if j in self.coming:
            tick = 1.0 + (self.coming[j] - 1.0) * self.stage.s.frame_end / self.stage.F
            for actor in self.stage.hair:
                self.queue[actor.prepare] = tick, self.pool.submit(actor.prepare, tick)
        return now

    def shutdown(self, *, wait):
        self.pool.shutdown(wait=wait, cancel_futures=True)


def main(work, starts):
    start = time.monotonic()
    d = Path(__file__).resolve().parent
    sys.path[:0] = [str(d), str(d.parent)]
    import bpy
    import deliver
    import light
    import sequence
    import shutter
    from five import device, report
    from snow_gpu import composite

    shot = "19"
    cast = {"Lead", "Senior", "Junior", "Pony", "Bob"}
    config = dict(
        shot=shot,
        width=1280,
        preview=False,
        spp=18,
        crf=16.3,
        bitrate=5150,
        shutter=100.0,
        source=deliver.render_sources(),
        inputs=deliver.take_inputs(work, shot),
    )
    chunks = [f for f in deliver.sections(shot) if f.start in starts]
    stage = sequence.Company(work, shot)
    try:
        assert set(stage.actors) == cast and stage.F == 116 and len(stage.hair) == 5
        device(stage.s)
        stage.s.cycles.use_denoising = False
        light.photograph = composite
        shutter.configure = functools.lru_cache(maxsize=1)(shutter.configure)
        Ahead(stage, [i for f in chunks for i in f])
        backend = dict(
            blender=bpy.app.version_string,
            adapter=deliver.digest(Path(__file__)),
            compositor=deliver.digest(d / "snow_gpu.py"),
            filter="Compositor OIDN HDR FAST + raw mix + glow",
            cloth={
                name: json.loads((work / f"cloth/19-{name}.json").read_bytes()) for name in sorted(cast)
            },
            displays={
                name: list(bpy.data.images[name].size)
                for name in ("Kana | dye sublimation", "Team chat | evening")
            },
        )
        for frames in chunks:
            folder = work / str(frames.start)
            stage.render(
                folder,
                frames,
                config["width"],
                config["spp"],
                ledger=folder / "run-000.jsonl",
                shutter=config["shutter"],
            )
            done, setup = deliver.read_ledger(
                folder, shot, frames, config["width"], config["spp"], config["shutter"]
            )
            assert set(done) == set(frames) and set(setup) == cast
            info = dict(
                config={**config, "first": frames[0], "last": frames[-1]},
                frames=[done[i] for i in frames],
                setup=setup,
                backend=backend,
                elapsed=round(time.monotonic() - start, 3),
            )
            (folder / "info.json").write_text(json.dumps(info))
            report(block=frames.start, last=frames[-1], elapsed=info["elapsed"])
            start = time.monotonic()
    finally:
        stage.close()


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    main(Path(args[0]), set(map(int, args[1:])))
