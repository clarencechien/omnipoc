"""Optional one-off L4 runs for six portraits. Dry unless --render is passed."""

import argparse
from datetime import datetime, UTC
from decimal import Decimal
import fcntl
import hashlib
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

D = Path(__file__).resolve().parent
Q = D.parent
sys.path[:0] = [str(D), str(Q)]
from xr_acting import CUTS

LIMIT = Decimal("2.60")  # leave 40 cents of the three-dollar allowance unused
TIMEOUT = dict(Bob=1040, Pony=1150, Junior=685, Senior=685, Host=685, Lead=785)


def add_assets(files, work, name):
    if name not in CUTS:
        raise ValueError(name)
    prefix = "kanpai/blender/anime/casting/quest/"
    for item in [
        "motionlab/" + s
        for s in (
            "reaction.py",
            "portrait.py",
            "likeness.py",
            "refinement.py",
            "xr_acting.py",
            "face_signal.py",
            "xr-curves.json",
        )
    ] + ["lab/" + s + ".py" for s in ("audition", "field", "roots", "fingers", "sources")]:
        files[prefix + item] = Q / item
    # Send only this actor's authored motion, no sound or model weights.
    for path in list(files):
        if path.startswith("work/motion/"):
            del files[path]
    paths = ["motion/11-" + name + ".npz"]
    if name in ("Bob", "Pony"):
        paths += ["lab/" + name + "/" + s for s in ("field.npz", "links.npz")]
        paths += ["lab/hands/Wave.npz"]
    for path in paths:
        files["work/" + path] = work / path


def spans(name):
    lo, hi = CUTS[name]
    mid = (lo + hi) // 2
    return [(lo, mid), (mid + 1, hi)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("actor", choices=CUTS)
    p.add_argument(
        "--retake", action="store_true", help="Keep the original and use a shorter timeout"
    )
    p.add_argument("--render", action="store_true")
    args = p.parse_args()
    from gpu import pack, submit, compute_bound

    name = args.actor
    take = name + "-retake" if args.retake else name
    if args.retake:
        history = args.output / (name + ".jsonl")
        if not history.exists() or not json.loads(history.read_text().splitlines()[-1]).get(
            "closed"
        ):
            raise ValueError("Expected the original job to have closed")
    opts = SimpleNamespace(
        shot="03",
        portrait=name,
        output=args.output.resolve() / take,
        samples=20,
        cores=4,
        ram=11,
        gpu="L4",
        timeout=460 if args.retake else TIMEOUT[name],
    )
    raw = pack("03", args.work.resolve(), portrait=name)

    def price(sec):
        return compute_bound(opts.gpu, opts.cores, opts.ram, sec + 65)

    estimate = price(opts.timeout)
    planned = sum(price(v) for v in TIMEOUT.values()) + (estimate if args.retake else 0)
    record = dict(
        portrait=name,
        shot=opts.shot,
        segments=spans(name),
        cores=opts.cores,
        ram=opts.ram,
        gpu=opts.gpu,
        timeout=opts.timeout,
        spp=opts.samples,
        reserved=str(estimate),
        start=datetime.now(UTC).isoformat(),
        bytes=len(raw),
        sha256=hashlib.sha256(raw).hexdigest(),
    )
    print(take, len(raw), "ceiling USD", estimate, "planned USD", planned, flush=True)
    if planned > LIMIT:
        raise ValueError("Over budget")
    if not args.render:
        return
    folder = opts.output.parent
    folder.mkdir(exist_ok=True, parents=True)
    with (folder / "budget.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        total = sum(
            Decimal(json.loads(f.read_text().splitlines()[0])["reserved"])
            for f in folder.glob("*.jsonl")
        )
        if total + estimate > LIMIT:
            raise ValueError("Insufficient allowance")
        (opts.output / "parts").mkdir(parents=True, exist_ok=False)
        journal = (folder / (take + ".jsonl")).open("x")
        t = time.monotonic()

        def log(line):
            entry = dict(wall=round(time.monotonic() - t, 2), **line)
            print(json.dumps(entry), file=journal, flush=True)
            if not set(line) & {"app_id", "sandbox_id", "received"}:
                print(name, entry, flush=True)

        log(record)
    with journal:
        submit(opts, raw, spans(name), log)


if __name__ == "__main__":
    main()
