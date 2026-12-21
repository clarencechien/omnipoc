"""Offload 30b or 19 render sections while other shots continue locally.

Dry run unless --render JOURNAL.jsonl is present. One ephemeral GPU.
The editor's original audio never leaves the local machine.
"""

import argparse
from decimal import Decimal
import hashlib
import inspect
import io
import json
import os
from pathlib import Path
import secrets
import signal
import subprocess
import sys
import tempfile
import time
import zipfile

from modal_five import modal, blender_image, protect, send_output, receive

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent))
import deliver

PLANS = {
    "30b": ("snow_gpu.py", "L40S", 23, 119.0, ("Lead",)),
    "19": ("office_gpu.py", "L4", 18, 100.0, ("Lead", "Junior", "Senior", "Pony", "Bob")),
}
PILLOW = "a625df9a2a5597fa5e5266e01aefc82604bb85d291e3547981e863560d75da6c"


def compute_bound(gpu, cpu, ram, seconds):
    """Conservative public rates, 2026-12-21. Excludes builds and transfer charges."""
    prices = {"L4": Decimal("0.000206"), "L40S": Decimal("0.000553")}
    per_second = prices[gpu] + cpu * Decimal("0.00003942") + ram * Decimal("0.00000667")
    return seconds * per_second


def sections(shot):
    return {f.start: f for f in deliver.sections(shot)}


def add_office_assets(files, wheel, fonts):
    # The projector is Blender 4.3's private Python 3.11. Avoid sending
    # a local site-packages tree or requiring pip access on the GPU.
    if not wheel or not wheel.is_file() or deliver.digest(wheel) != PILLOW:
        raise ValueError("Use the pinned Pillow 13.0.0 Linux CPython 3.11 wheel in BUILD.md")
    files["work/pillow.whl"] = wheel
    for face in ("Regular", "Bold"):
        name = f"NotoSansCJK-{face}.ttc"
        files["work/fonts/" + name] = fonts / name


def package(work, shot, wheel=None, fonts=None):
    """Explicit list, including the immutable source set used for resume hashes."""
    modules = """
        actor armscye art blocking blocks bones capture contact cuts deform deliver draft
        drape eyewear face fit glassware grip_fit groom3 handpose horizon izakaya joints
        key_fit lasts lens light lighting location measure needle office performer recover
        rehearsal river scenery seating sequence shapes shutter sizing slosh snacks studio
        suitroom table_fit tailor tavern timeline trousers winter wisp workstation
        study/duet study/five study/snow_gpu
    """.split()
    paths = """
        casting/cloth.cpp casting/strand.cpp casting/data/fit.npz casting/data/keys.npz
        casting/data/patterns.npz casting/data/table.npz casting/data/grip.json
        voice.py stitch/tracking.py stitch/fingers.npy
    """.split() + ["casting/" + name + ".py" for name in modules]
    files = {"anime/" + p: D.parents[1] / p for p in paths}
    layout = f"atelier/shots/{shot}.blend"
    files["anime/" + layout] = D.parents[1] / layout
    if shot == "19":
        files["anime/casting/study/office_gpu.py"] = D / "office_gpu.py"
        add_office_assets(files, wheel, fonts)
    for actor in PLANS[shot][4]:
        name = f"motion/{shot}-{actor}.npz"
        files["work/" + name] = work / name
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for name, src in sorted(files.items()):
            if src.resolve(strict=True) != src or not src.is_file():
                raise ValueError(name)
            if src.suffix == ".blend" and src.stat().st_size < 100000:
                raise ValueError("Fetch the original .blend with Git LFS")
            z.writestr(
                zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)),
                src.read_bytes(),
                compress_type=(
                    zipfile.ZIP_DEFLATED
                    if src.suffix in (".py", ".cpp", ".json")
                    else zipfile.ZIP_STORED
                ),
            )
    payload = out.getvalue()
    if len(payload) > (52 if shot == "30b" else 155) * 1024**2:
        raise ValueError("Review scene size before requesting a GPU")
    # Prove the self-contained copy reproduces both hashes before billing starts.
    with tempfile.TemporaryDirectory() as folder:
        with zipfile.ZipFile(io.BytesIO(payload)) as z:
            z.extractall(folder)
        check = subprocess.check_output(
            [
                sys.executable,
                "-B",
                "-c",
                "from pathlib import Path; import deliver,json; "
                f"print(json.dumps([deliver.render_sources(),deliver.take_inputs(Path('../../work'), {shot!r})]))",
            ],
            cwd=Path(folder) / "anime/casting",
        )
        if json.loads(check) != [deliver.render_sources(), deliver.take_inputs(work, shot)]:
            raise ValueError("GPU package is missing renderer or motion inputs")
    return payload


def pack_part(work, first):
    """Encode a closed group of frames without blocking the next Cycles exposure."""
    import hashlib
    import io
    import json
    import zipfile
    import deliver

    folder = work / str(first)
    info = json.loads((folder / "info.json").read_bytes())
    c = info["config"]
    frames = range(c["first"], c["last"] + 1)
    assert c["shot"] in ("30b", "19") and frames.start == first and len(frames) == len(info["frames"])
    movie = folder / "picture.mp4"
    deliver.encode(folder, c["shot"], frames, movie, c["crf"], c["bitrate"])
    deliver.inspect(movie, len(frames), c["width"])
    raw = movie.read_bytes()
    info["sha256"] = hashlib.sha256(raw).hexdigest()
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("picture.mp4", raw)
        z.writestr(
            "info.json", json.dumps(info, separators=(",", ":")), compress_type=zipfile.ZIP_DEFLATED
        )
    return out.getvalue()


def section_worker(length, digest, starts, script):
    import collections
    import concurrent.futures
    import hashlib
    import io
    import json
    import os
    from pathlib import Path
    import subprocess
    import sys
    import tempfile
    import time
    import zipfile

    def report(**fields):
        line = ("REPORT " + json.dumps(fields) + "\n").encode("ascii")
        if len(line) > 4096 or os.write(1, line) != len(line):
            raise RuntimeError("Short status record")

    password = sys.stdin.buffer.read(64)
    raw = sys.stdin.buffer.read(length)
    if len(password) != 64 or hashlib.sha256(raw).hexdigest() != digest:
        raise RuntimeError("Short or corrupt input")
    report(started=True, payload=digest)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            z.extractall(root)
        src = root / "anime/casting"
        sys.path.insert(0, str(src))
        work = root / "work"
        if (work / "pillow.whl").is_file():
            with zipfile.ZipFile(work / "pillow.whl") as z:
                z.extractall(work / "pillow")
        cmd = [
            "/opt/blender/blender",
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "-t",
            "10",
            "--python-exit-code",
            "1",
            "-P",
            str(src / "study" / script),
            "--",
            str(work),
            *map(str, starts),
        ]
        env = {
            **os.environ,
            "KANPAI_LIB": str(work / "pillow"),
            "KANPAI_FONTS": str(work / "fonts"),
            "OMP_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUNBUFFERED": "1",
        }
        tail = collections.deque(maxlen=16)
        begin = time.monotonic()

        def send(first):
            data = pack_part(work, first)
            report(encoding=first, size=len(data))
            send_output(data, password)

        submitted = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            with subprocess.Popen(
                cmd,
                cwd=root,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
                env=env,
            ) as process:
                try:
                    for line in process.stdout:
                        line = line.strip()
                        if line.startswith("STUDY "):
                            fields = json.loads(line[6:])
                            report(**fields)
                            if "block" in fields:
                                submitted.append(pool.submit(send, fields["block"]))
                        elif line.startswith("FRAME "):
                            frame = json.loads(line[6:])
                            report(frame=frame["edit"], seconds=frame["elapsed"], pose=frame["pose"])
                            for job in submitted:
                                if job.done():
                                    job.result()
                        elif line.startswith(("SCENE ", "GUIDES ", "CAST ", "READY ", "SHUTTER ")):
                            report(setup=line[:480])
                        elif line and not line.startswith(("Fra:", "Saved:")):
                            tail.append(line[:350])
                    if process.wait():
                        raise RuntimeError("Blender failed\n" + "\n".join(tail))
                finally:
                    if process.poll() is None:
                        process.terminate()
                report(render_s=round(time.monotonic() - begin, 3))
            if len(submitted) != len(starts):
                raise RuntimeError("Blender did not close each section")
            for job in submitted:
                job.result()
        report(job_s=round(time.monotonic() - begin, 3))


def file_pair(work, frames, shot):
    base = work / "parts" / f"{shot}-{frames[0]:03}-{frames[-1]:03}"
    return base.with_suffix(".mp4"), base.with_suffix(".json")


def install(work, payload, frames, shot):
    """Recheck the exact production settings and decoded count, never overwrite a take."""
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        if (
            sorted(z.namelist()) != ["info.json", "picture.mp4"]
            or sum(i.file_size for i in z.infolist()) > 8 * 1024**2
        ):
            raise ValueError("Unexpected section archive")
        raw, metadata = z.read("picture.mp4"), z.read("info.json")
    info = json.loads(metadata)
    adapter, _, samples, shutter, names = PLANS[shot]
    expected = dict(
        shot=shot,
        first=frames[0],
        last=frames[-1],
        width=1280,
        preview=False,
        spp=samples,
        crf=16.3,
        bitrate=5150,
        shutter=shutter,
        source=deliver.render_sources(),
        inputs=deliver.take_inputs(work, shot),
    )
    if info["config"] != expected or hashlib.sha256(raw).hexdigest() != info["sha256"]:
        raise ValueError("Mismatched picture, renderer, motion or settings")
    if info["backend"]["adapter"] != deliver.digest(D / adapter):
        raise ValueError("Wrong Blender adapter")
    if shot == "19" and info["backend"]["compositor"] != deliver.digest(D / "snow_gpu.py"):
        raise ValueError("Wrong compositor")
    if [r["frame"]["edit"] for r in info["frames"]] != list(frames):
        raise ValueError("Wrong edit order")
    for row in info["frames"]:
        f = row["frame"]
        if (f["shot"], f["w"], f["h"], f["spp"], f["shutter"]) != (shot, 1280, 720, samples, shutter):
            raise ValueError("Frame settings changed")
        if set(row["hair"]) != set(names) or any(row["hair"][n]["audit_pairs"] <= 0 for n in names):
            raise ValueError("Missing hair log")
    movie, dest = file_pair(work, frames, shot)
    movie.parent.mkdir(exist_ok=True)
    if movie.exists() or dest.exists():
        raise FileExistsError(movie)
    with tempfile.TemporaryDirectory(dir=movie.parent) as temp:
        p = Path(temp) / "picture.mp4"
        p.write_bytes(raw)
        v = deliver.inspect(p, len(frames), 1280)
        if v["color_space"] != "bt709":
            raise ValueError("Wrong video colour space")
        decoded = subprocess.check_output(
            deliver.FF + ["-xerror", "-threads", "1", "-i", str(p), "-an", "-f", "framehash", "-"]
        )
        if len([x for x in decoded.splitlines() if not x.startswith(b"#")]) != len(frames):
            raise ValueError("Wrong decoded length")
        d = Path(temp) / "info.json"
        d.write_bytes(metadata + b"\n")
        os.link(p, movie)
        os.link(d, dest)
    return dict(saved=movie.stem, bytes=len(raw), sha256=info["sha256"])


def execute(app, work, payload, starts, write, timeout, shot, gpu, cpu, ram):
    script = PLANS[shot][0]
    entry = "\n\n".join(map(inspect.getsource, (protect, send_output, pack_part, section_worker)))
    digest = hashlib.sha256(payload).hexdigest()
    entry += f"\nsection_worker({len(payload)}, {digest!r}, {starts!r}, {script!r})\n"
    password = secrets.token_hex(32).encode("ascii")
    todo = list(starts)

    def accept(sealed, receipt):
        result = protect(sealed, password, decode=True)
        if hashlib.sha256(result).hexdigest() != receipt:
            raise RuntimeError("Invalid transfer checksum")
        write(install(work, result, sections(shot)[todo.pop(0)], shot))

    sb = modal.Sandbox.create(
        "python",
        "-u",
        "-c",
        entry,
        app=app,
        image=blender_image(),
        block_network=True,
        gpu=gpu,
        cpu=(float(cpu), float(cpu)),
        memory=(ram * 1024, ram * 1024),
        timeout=timeout,
    )
    try:
        write(dict(sandbox_id=sb.object_id, timeout=timeout, gpu=gpu, cores=cpu, ram_gib=ram))
        sb.stdin.write(password)
        chunk = 1024 * 1024
        for offset in range(0, len(payload), chunk):
            sb.stdin.write(payload[offset : offset + chunk])
            sb.stdin.drain()
        write(dict(uploaded=len(payload)))
        rest, _ = receive(sb, write, accept=accept)
        sb.wait()
        if sb.returncode:
            raise RuntimeError(f"GPU exit {sb.returncode}\n{sb.stderr.read()[-1500:]}")
        if rest or todo:
            raise RuntimeError(f"Missing sections {todo}")
    finally:
        if sb.returncode is None:
            sb.terminate(wait=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument(
        "--render", type=Path, metavar="JOURNAL.jsonl", help="Pay for one ephemeral GPU run"
    )
    parser.add_argument("--timeout", type=int, default=2700)
    parser.add_argument("--shot", choices=PLANS, default="30b")
    parser.add_argument("--gpu", choices=["L4", "L40S"], help="Default L40S for river, L4 for office")
    parser.add_argument("--compact", action="store_true", help="Cap at 5 CPU cores and 20 GiB")
    parser.add_argument(
        "--max-compute-usd", type=Decimal, help="Reject an over-budget GPU + CPU + RAM time limit"
    )
    parser.add_argument("--wheel", type=Path, help="Only for the office")
    parser.add_argument(
        "--fonts", type=Path, default=Path(os.getenv("KANPAI_FONTS", "/usr/share/fonts/opentype/noto"))
    )
    parser.add_argument("--starts", type=int, nargs="+")
    args = parser.parse_args()
    work = args.work.resolve()
    plan = sections(args.shot)
    starts = sorted(set(args.starts or plan))
    if not set(starts).issubset(plan):
        parser.error(f"Choose section starts from {list(plan)}")
    if not 60 <= args.timeout <= 2700:
        parser.error("Timeout must be 60..2700 seconds")
    gpu = args.gpu or PLANS[args.shot][1]
    cpu, ram = (5, 20) if args.compact else (6, 24)
    estimate = compute_bound(gpu, cpu, ram, args.timeout)
    print(gpu, cpu, "cores", ram, "GiB", args.timeout, "s max, compute allowance USD", estimate)
    if args.max_compute_usd is not None and (
        not args.max_compute_usd.is_finite() or estimate > args.max_compute_usd
    ):
        parser.error("Estimated compute exceeds --max-compute-usd. Check prices and reduce --timeout.")
    raw = package(work, args.shot, args.wheel, args.fonts)
    print("input", len(raw), hashlib.sha256(raw).hexdigest(), "sections", starts, flush=True)
    if args.render is None:
        print("Dry run, no GPU requested")
        return
    if args.render.suffix != ".jsonl":
        parser.error("Use an unused .jsonl journal")
    for first in starts:
        if any(p.exists() for p in file_pair(work, plan[first], args.shot)):
            parser.error(f"Section {first} already exists")
    app = modal.App("kanpai-" + args.shot + "-sections")
    start = time.monotonic()

    def stop(*_):
        raise TimeoutError("Client deadline")

    with args.render.open("x") as log:

        def write(fields):
            line = json.dumps({"wall_s": round(time.monotonic() - start, 3), **fields})
            print(line, file=log, flush=True)
            if not ("app_id" in fields or "sandbox_id" in fields or "received" in fields):
                if "frame" not in fields or fields["frame"] % 10 == 0 or fields["frame"] in (1, 2, 3):
                    print(line, flush=True)

        signal.signal(signal.SIGALRM, stop)
        signal.alarm(args.timeout + 155)
        try:
            with app.run():
                write(dict(app_id=app.app_id, starts=starts, shot=args.shot))
                execute(app, work, raw, starts, write, args.timeout, args.shot, gpu, cpu, ram)
        finally:
            signal.alarm(0)
            write(dict(client_closed=True))


if __name__ == "__main__":
    main()
