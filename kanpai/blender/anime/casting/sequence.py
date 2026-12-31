"""Assemble an actual scored shot and photograph arbitrary output frames in Cycles."""

import sys, bpy, json, time, gc, argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from actor import Actor
from performer import bake, check
from location import load, on_laptops, before
from blocking import CAST, BOUNDS, Take
from wisp import Hair
import strand_tasks
from drape import costume
from studio import shoot
from lens import expose, lens


def seconds(then):
    return round(time.monotonic() - then, 3)


def memory():
    try:
        return round(int(Path("/sys/fs/cgroup/memory.current").read_text()) / 2**30, 3)
    except OSError:
        return None


def compact_pages(ceiling):
    """Limit fragmentation during heavy sequential BVH rebuilds.

    This opt-out affects only this Blender worker and its child processes.
    Some Linux / Embree combinations keep large, partially occupied pages
    while cycling the character buffers. An unsupported option is harmless.
    """
    if not (sys.platform.startswith("linux") and ceiling and 0 < ceiling <= 16):
        return
    import ctypes as C

    prctl = getattr(C.CDLL(None), "prctl", None)
    if prctl is not None:
        set_thp_disable = 41  # PR_SET_THP_DISABLE in linux/prctl.h
        status = prctl(set_thp_disable, C.c_ulong(1), C.c_ulong(0), C.c_ulong(0), C.c_ulong(0))
        if not status:
            print("MEMORY using normal pages in this worker", flush=True)


def resident():
    """Include the shared PNG store, exclude page cache. Linux cgroup v2."""
    try:
        d = dict(r.split() for r in Path("/sys/fs/cgroup/memory.stat").read_text().splitlines())
        # Some runners count anonymous allocations later than LRU updates.
        active = max(int(d["anon"]) + int(d["shmem"]), int(d["active_anon"]) + int(d["inactive_anon"]))
        return round((active + int(d["kernel"])) / 2**30, 3)
    except (OSError, KeyError):
        return None


class Company:
    def __init__(self, work, shot, *, names=None, preview=False, cloth=True, hair=True, original=False):
        self.work = work
        self.shot = shot
        self.s = s = load(shot)
        self.F = BOUNDS[shot][1] - BOUNDS[shot][0]
        actors = {}
        self.hair = []
        self.old = set(s.objects)
        tracks = [
            Take(work / "motion", shot, who)
            for who in CAST
            if (work / "motion" / (shot + "-" + who + ".npz")).exists()
        ]
        assert all(t.F == s.frame_end and t.output == self.F for t in tracks)
        if shot == "19":
            on_laptops(s, tracks)
        for t in tracks:
            if names and t.who not in names:
                continue
            start = time.monotonic()
            a = Actor(t.who, detail=int(not preview), shot=shot)
            a.setup()
            bake(a, t)
            if cloth:
                costume(s, a, work)
            if t.walk:
                from winter import scarf

                scarf(a, work)
            if hair and not preview:
                self.hair.append(Hair(a, work))
            check(s, a, [1, round(t.F * 0.513), t.F])
            actors[a.who] = a
            gc.collect()
            print("CAST", shot, a.who, "time", seconds(start), "memory", memory(), flush=True)
        self.actors = actors
        self.cam = lens(s)
        self.worker = None
        self.prepared = {}
        if self.hair:
            self.worker = ThreadPoolExecutor(max_workers=min(4, len(self.hair)))
        self.notes = []
        self.new = set(s.objects) - self.old
        self.original = original
        if not original:
            from art import dress

            self.stage = dress(s, self)
        print("READY", shot, "memory", memory(), "objects", len(s.objects), flush=True)

    def goto(self, j, *, prefetch=False):
        s = self.s
        now = before(s, j)
        futures = strand_tasks.prepare_at(self.prepared, self.worker, self.hair, now)
        expose(s, self.cam, self.actors, j, now)
        if not self.original:
            self.stage.pose(j, now)
        for h, p in zip(self.hair, futures):
            h.pose(now, p.result())
        if prefetch and self.hair and j < self.F:
            # The arrays above are now copied into Blender. As in Troupe.pose,
            # use only the numerical hair solver off the main thread, at the
            # fractional sample used by location.before for the next exposure.
            next_time = 1.0 + j * s.frame_end / self.F
            strand_tasks.prefetch(self.prepared, self.worker, self.hair, next_time)
        bpy.context.view_layer.update()
        return now

    def render(self, folder, frames, width, spp, proof=False, ledger=None, ceiling=None, shutter=0.0):
        from shutter import configure

        configure(self, shutter)
        start = time.monotonic()
        height = round(width * 9 / 16)
        self.s.cycles.samples = spp
        folder.mkdir(parents=True, exist_ok=True)
        ext = ".jpg" if proof else ".png"
        for j in frames:
            t = time.monotonic()
            frame = self.goto(j)
            step = seconds(t)
            stem = self.shot + f"-{j:03d}"
            dest = folder / (stem + ext)
            shoot(self.s, dest, width, height, denoise=spp >= 4, quality=97)
            assert dest.exists() and dest.stat().st_size > 1024
            row = dict(
                shot=self.shot,
                edit=j,
                frame=round(frame, 6),
                w=width,
                h=height,
                spp=spp,
                pose=step,
                shutter=shutter,
                elapsed=seconds(t),
                memory=memory(),
                resident=resident(),
                bytes=dest.stat().st_size,
            )
            self.notes.append(row)
            if ledger:
                with ledger.open("a") as stream:
                    record = dict(row=row, hair={h.a.who: h.samples[-1] for h in self.hair})
                    if j == frames[0]:
                        record["setup"] = {h.a.who: h.summary for h in self.hair}
                    print(json.dumps(record, separators=(",", ":")), file=stream)
            print("FRAME", json.dumps(row), flush=True)
            if ceiling and row["resident"] and row["resident"] >= ceiling and j != frames[-1]:
                print("PAUSE", j, "reload to release cached geometry", flush=True)
                break
        print("FINISH", self.shot, len(self.notes), seconds(start), flush=True)

    def close(self):
        if self.worker:
            self.worker.shutdown(wait=True)
        if self.notes:
            table = self.work / ("timing-" + self.shot + ".json")
            table.write_text(json.dumps(self.notes, indent=2) + "\n")
            for h in self.hair:
                h.dump()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("shot", choices=BOUNDS)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--frames", type=int, nargs="+")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--spp", type=int, default=16)
    parser.add_argument("--shutter", type=float, default=0.0, help="Cycles shutter angle (degrees)")
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--ceiling", type=float, help="Restart between frames at this many GiB")
    parser.add_argument("--cast", nargs="+", choices=CAST)
    for option in ["preview", "static-cloth", "static-hair", "proof", "original"]:
        parser.add_argument("--" + option, action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    compact_pages(args.ceiling)
    stage = Company(
        args.work.resolve(),
        args.shot,
        names=args.cast,
        preview=args.preview,
        cloth=not args.static_cloth,
        hair=not args.static_hair,
        original=args.original,
    )
    try:
        stage.render(
            args.folder.resolve(),
            args.frames or list(range(1, stage.F + 1)),
            args.width,
            args.spp,
            args.proof,
            args.ledger,
            args.ceiling,
            args.shutter,
        )
    finally:
        stage.close()


if __name__ == "__main__":
    main()
