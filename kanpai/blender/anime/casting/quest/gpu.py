"""Single-use GPU worker for a paid shot. Defaults to a free, offline validation.
Identities and Modal log IDs stay in the local work directory. No soundtrack or Git data is sent.
"""

import argparse, fcntl, hashlib, inspect, io, json, os, secrets, signal, sys, tempfile, time, zipfile
from datetime import datetime, UTC
from decimal import Decimal
from pathlib import Path

D = Path(__file__).resolve().parent
CAST = D.parent
sys.path.insert(0, str(CAST / "study"))
from modal_five import modal, blender_image, protect, send_output, receive
from modal_sections import compute_bound
from score import IDS, LENGTH, CASTING, MV
from spool import accepted, chunks, install, key

LIMIT = Decimal("29.20")  # retain $0.80 for non-render charges
BASE = """actor armscye art blocking blocks bones capture contact cuts deform deliver draft
        drape eyewear face fit glassware grip_fit groom3 handpose horizon izakaya joints
        key_fit lasts lens light lighting location measure needle office performer recover
        rehearsal river scenery seating sequence shapes shutter sizing slosh snacks studio
        suitroom table_fit tailor tavern timeline trousers winter wisp workstation
        study/duet study/five study/snow_gpu""".split()


def assets(shot, work):
    sources = ["score", "stage", "shoot", "spool"]
    files = {"anime/casting/" + name + ".py": CAST / (name + ".py") for name in BASE}

    def take(origin, *actors):
        for actor in actors:
            name = f"motion/{origin}-{actor}.npz"
            files["work/" + name] = work / name

    def layout(origin):
        name = f"atelier/shots/{origin}.blend"
        files["anime/" + name] = CAST.parent / name

    if shot in ("01", "14", "29b", "30c"):
        sources += ["alley"]
    elif shot == "02":
        sources += ["alley", "players", "doorway"]
        take("30b", "Lead")
    elif shot == "25":
        sources += ["players", "counter"]
        take("28d", "Lead")
    elif shot in ("05", "08"):
        sources += ["players", "counter"]
        take("28d", "Host")
    elif shot == "07":
        sources += ["players", "workplace", "gestures", "companion"]
        take("19", "Lead")
    elif shot == "06":
        sources += ["players", "workplace", "gait"]
        take("30b", "Lead")
    elif shot == "04":
        sources += ["players", "workplace"]
        take("19", "Lead")
    elif shot == "30a":
        sources += ["players", "doorway", "alley", "gait"]
        take("28d", "Junior", "Bob", "Pony", "Senior")
        take("30b", "Lead")
    elif shot == "29a":
        sources += ["players", "checkout", "finale", "gestures", "celebrate"]
        take("28d", "Lead", "Junior", "Bob", "Pony", "Host")
        layout("28d")
    elif shot == "24":
        sources += ["players", "morning", "vanity", "gestures"]
        take("28d", "Lead")
    elif shot in ("21", "28a"):
        sources += ["players", "dining", "celebrate", "party", "gestures", "finale"]
        if shot == "21":
            take("28d", "Bob", "Junior", "Lead", "Pony", "Senior")
            take("11", "Host")
        else:
            take("11", "Bob", "Junior", "Lead", "Pony", "Senior", "Host")
        layout("11")
    elif shot == "20":
        sources += [
            "players",
            "workplace",
            "workday",
            "gait",
            "launch",
            "companion",
            "gestures",
            "celebrate",
        ]
        take("28d", "Bob", "Junior", "Lead", "Pony", "Senior")
    elif shot == "18":
        sources += [
            "players",
            "workplace",
            "workday",
            "gait",
            "launch",
            "companion",
            "gestures",
            "celebrate",
            "counter",
        ]
        take("28d", "Lead", "Junior")
        take("30b", "Lead")
    elif shot == "17":
        sources += [
            "players",
            "workplace",
            "workday",
            "gait",
            "launch",
            "companion",
            "gestures",
            "celebrate",
        ]
        take("30b", "Lead")
        take("28d", "Junior", "Pony")
    elif shot in ("22", "23"):
        sources += ["players", "workplace", "line", "commute", "gestures", "celebrate", "gait"]
        take("30b", "Lead")
    elif shot == "16":
        sources += ["players", "workplace", "line", "commute", "gestures", "celebrate"]
        take("28d", "Lead")
    elif shot == "15":
        sources += ["players", "workplace", "clinic", "gestures"]
        take("19", "Lead", "Senior")
    elif shot in ("09", "10", "12", "13", "26", "27", "28b", "28c"):
        sources += ["players", "dining", "celebrate", "party", "gestures"]
        take("11", "Junior", "Senior")
        if shot == "09":
            take("28d", "Lead")
        else:
            if shot in ("10", "26", "27"):
                sources.append("confection")
            take("11", "Lead")
            if shot == "27":
                take("11", "Bob", "Pony")
            if shot == "10":
                take("28d", "Host")
        layout("11")
    elif shot == "03":
        sources += ["players", "dining"]
        take("11", "Bob", "Pony", "Junior", "Senior", "Host")
        layout("11")
    else:
        raise ValueError("No pack list for " + shot)
    if "players" in sources:
        sources += ["vowels"]
        files["anime/casting/quest/vowels.json"] = D / "vowels.json"
    for name in sources:
        files["anime/casting/quest/" + name + ".py"] = D / (name + ".py")
    for name in ("voice.py", "stitch/tracking.py", "stitch/fingers.npy"):
        files["anime/" + name] = CAST.parent / name
    for name in (
        "data/fit.npz",
        "data/patterns.npz",
        "data/keys.npz",
        "data/table.npz",
        "data/grip.json",
        "cloth.cpp",
        "strand.cpp",
    ):
        files["anime/casting/" + name] = CAST / name
    # This path must match score.py inside the isolated worker.
    files["kanpai/results/gpt-image/mv/camera.txt"] = MV / "camera.txt"
    fonts = Path(os.getenv("KANPAI_FONTS", "/usr/share/fonts/opentype/noto"))
    for name in ("NotoSansCJK-Bold.ttc", "NotoSerifCJK-Bold.ttc"):
        files["work/fonts/" + name] = fonts / name
    return {
        ("kanpai/blender/" + name if name.startswith("anime/") else name): src
        for name, src in files.items()
    }


def pack(shot, work, *, portrait=None):
    files = assets(shot, work)
    if portrait is not None:
        if shot != "03":
            raise ValueError("Close inserts require the dining setup")
        from motionlab.reaction_gpu import add_assets

        add_assets(files, work, portrait)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for name, p in sorted(files.items()):
            if (
                p.resolve(strict=True) != p
                or not p.is_file()
                or ".." in Path(name).parts
                or Path(name).is_absolute()
            ):
                raise ValueError(name)
            if (
                p.suffix in (".mp3", ".wav", ".mp4", ".toml", ".env", ".txt")
                and name != "kanpai/results/gpt-image/mv/camera.txt"
            ):
                raise ValueError(name)
            if p.suffix == ".blend" and p.stat().st_size < 100000:
                raise ValueError("Missing LFS data")
            z.writestr(
                zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)),
                p.read_bytes(),
                compress_type=(
                    zipfile.ZIP_STORED
                    if p.suffix in (".npz", ".blend", ".whl")
                    else zipfile.ZIP_DEFLATED
                ),
            )
    payload = out.getvalue()
    if len(payload) > 190 * 2**20:
        raise ValueError("Check payload sizes")
    return payload


def remote(length, checksum, shot, segments, spp, threads, portrait=None):
    import collections, concurrent.futures, hashlib, io, json, os, subprocess, sys, tempfile, time, zipfile
    from pathlib import Path

    def report(**row):
        packet = ("REPORT " + json.dumps(row) + "\n").encode("ascii")
        if len(packet) > 4096 or os.write(1, packet) != len(packet):
            raise RuntimeError("Invalid progress message")

    password = sys.stdin.buffer.read(64)
    data = sys.stdin.buffer.read(length)
    if len(password) != 64 or hashlib.sha256(data).hexdigest() != checksum:
        raise ValueError("Incomplete archive")
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            z.extractall(base)
        work = base / "work"
        code = base / "kanpai/blender/anime/casting/quest"
        sys.path.insert(0, str(code))
        import spool

        if (work / "pillow.whl").exists():
            with zipfile.ZipFile(work / "pillow.whl") as z:
                z.extractall(work / "pillow")
        env = dict(
            os.environ,
            KANPAI_LIB=str(work / "pillow"),
            KANPAI_FONTS=str(work / "fonts"),
            PYTHONDONTWRITEBYTECODE="1",
            OMP_NUM_THREADS="1",
            OPENBLAS_NUM_THREADS="1",
            PYTHONUNBUFFERED="1",
        )
        frames = [j for lo, hi in segments for j in range(lo, hi + 1)]
        cmd = [
            "/opt/blender/blender",
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "-t",
            str(threads),
            "--python-exit-code",
            "1",
            "-P",
            str(code / "shoot.py"),
            "--",
            str(work),
            shot,
            "--gpu",
            "--samples",
            str(spp),
            "--frames",
            *map(str, frames),
        ]
        if portrait is not None:
            cmd.extend(["--portrait", portrait, "--out", str(work / "frames" / shot)])
        start = time.monotonic()

        def send(lo, hi):
            p = base / (spool.key(shot, lo, hi) + ".mp4")
            meta = spool.encode_png(work, shot, lo, hi, spp, "gpu", p)
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr(
                    "summary.json",
                    json.dumps(meta, separators=(",", ":")),
                    compress_type=zipfile.ZIP_DEFLATED,
                )
                z.write(p, "shot.mp4")
            report(encoded=meta["id"], bytes=meta["bytes"])
            send_output(buf.getvalue(), password)

        tail = collections.deque(maxlen=16)
        tasks = []
        ends = {hi: lo for lo, hi in segments}
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            with subprocess.Popen(
                cmd,
                cwd=base,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                env=env,
                text=True,
                errors="replace",
            ) as proc:
                try:
                    for row in proc.stdout:
                        line = row.strip()
                        if line.startswith("KFRAME "):
                            m = json.loads(line[7:])
                            i = m["index"]
                            report(frame=i, seconds=m["seconds"], pose=m["pose"])
                            if i in ends:
                                tasks.append(pool.submit(send, ends[i], i))
                            for task in tasks:
                                if task.done():
                                    task.result()
                        elif line.startswith(
                            ("READY ", "STUDY ", "CAST ", "GUIDES ", "SCENE ", "DONE ")
                        ):
                            report(stage=line[:260])
                        elif line and not line.startswith(("Fra:", "Saved:", "Time:")):
                            tail.append(line[:260])
                    if proc.wait():
                        report(error=" ".join(tail)[-1700:])
                        raise RuntimeError("Blender failed")
                finally:
                    if proc.poll() is None:
                        proc.terminate()
            if len(tasks) != len(segments):
                raise RuntimeError("Missing batches")
            for task in tasks:
                task.result()
        report(complete=True, job_seconds=round(time.monotonic() - start, 3))


def read_spend(receipts):
    """Price an interrupted run at its full reserved allowance until reconciled."""
    costs = {}
    summary = receipts / "costs.json"
    bill = json.loads(summary.read_bytes()) if summary.exists() else {"jobs": {}}
    for f in sorted(receipts.glob("render-*.jsonl")):
        rows = [json.loads(x) for x in f.read_text().splitlines() if x.strip()]
        if not rows:
            raise ValueError("Review empty receipt " + str(f))
        r = rows[0]
        v = Decimal(r["reserved"])
        closed = [x for x in rows if x.get("closed")]
        posted = Decimal(bill["jobs"].get(f.stem, "0"))
        if closed:
            elapsed = int(closed[-1]["wall"]) + 16
            v = min(v, compute_bound(r["gpu"], r["cores"], r["ram"], elapsed))
            if posted > 0:
                age = (
                    datetime.fromisoformat(bill["at"]) - datetime.fromisoformat(r["start"])
                ).total_seconds() - elapsed
                tariff = {"L4": Decimal(".000206"), "L40S": Decimal(".000553")}[r["gpu"]]
                # Only reconcile a closed job after a subsequent billing report covers it.
                # Keep 15 percent over the greater of applied rates and posted total.
                if age >= 1800 and posted >= tariff * elapsed * Decimal(".85"):
                    rate = (
                        tariff + Decimal(".0000131") * r["cores"] + Decimal(".00000222") * r["ram"]
                    )
                    v = min(v, max(rate * elapsed, posted) * Decimal("1.15"))
        costs[f.stem] = max(v, posted)
    return costs


def submit(a, raw, segments, log):
    entry = "\n\n".join(inspect.getsource(fn) for fn in (protect, send_output, remote))
    sha = hashlib.sha256(raw).hexdigest()
    portrait = getattr(a, "portrait", None)
    entry += f"\nremote({len(raw)},{sha!r},{a.shot!r},{segments!r},{a.samples},{a.cores*2},{portrait!r})\n"
    pwd = secrets.token_hex(32).encode("ascii")
    todo = list(segments)

    def accept(sealed, checksum):
        result = protect(sealed, pwd, decode=True)
        if hashlib.sha256(result).hexdigest() != checksum or not todo:
            raise RuntimeError("Bad transfer")
        lo, hi = todo[0]
        with tempfile.TemporaryDirectory(dir=a.output / "parts") as d:
            src = Path(d) / "batch.mp4"
            with zipfile.ZipFile(io.BytesIO(result)) as z:
                meta = json.loads(z.read("summary.json"))
                meta["bundle"] = sha
                src.write_bytes(z.read("shot.mp4"))
            log(install(a.output, src, meta, a.shot, lo, hi, a.samples, "gpu"))
        todo.pop(0)

    app = modal.App("kanpai-quest-" + a.shot)
    with app.run():
        log(dict(app_id=app.app_id))
        sb = modal.Sandbox.create(
            "python",
            "-u",
            "-c",
            entry,
            app=app,
            image=blender_image(),
            block_network=True,
            gpu=a.gpu,
            cpu=(float(a.cores), float(a.cores)),
            memory=(a.ram * 1024, a.ram * 1024),
            timeout=a.timeout,
        )
        try:
            log(dict(sandbox_id=sb.object_id))
            sb.stdin.write(pwd)
            for i in range(0, len(raw), 1048576):
                sb.stdin.write(raw[i : i + 1048576])
                sb.stdin.drain()
            log(dict(upload=len(raw)))
            rest, _ = receive(sb, log, accept=accept)
            sb.wait()
            if sb.returncode:
                raise RuntimeError("Worker failed " + sb.stderr.read()[-1200:])
            if rest or todo:
                raise RuntimeError("Unconfirmed sections " + str(todo))
        finally:
            if sb.returncode is None:
                sb.terminate(wait=True)
            log(dict(closed=True, code=sb.returncode))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("shot", choices=sorted(set(IDS) - set(CASTING)))
    ap.add_argument("--gpu", choices=("L4", "L40S"), default="L4")
    ap.add_argument("--cores", type=int, choices=range(2, 9), default=4)
    ap.add_argument("--ram", type=int, choices=range(6, 33), default=12)
    ap.add_argument("--samples", type=int, choices=range(10, 65), default=20)
    ap.add_argument("--starts", type=int, nargs="+")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument(
        "--retake",
        help="Store selected replacement batches in work/retakes/NAME, keeping the main budget ledger.",
    )
    ap.add_argument(
        "--render", action="store_true", help="Request one paid GPU. Omit for a local dry run."
    )
    a = ap.parse_args()
    a.work = a.work.resolve()
    if not 60 <= a.timeout <= 7200:
        ap.error("Choose a timeout between 60 and 7200 seconds")
    receipts = a.work / "receipts"
    receipts.mkdir(parents=True, exist_ok=True)
    a.output = a.work
    if a.retake is not None:
        if not a.starts or not a.retake or not a.retake.replace("-", "").isalnum():
            ap.error("Use --retake NAME with --starts and an alphanumeric name")
        a.output = a.work / "retakes" / a.retake
        if a.output.resolve() != a.output:
            ap.error("Use a local retake directory")
        if len(accepted(a.work, a.shot)) != LENGTH[a.shot]:
            ap.error("Complete the original shot before requesting a retake")
    if a.render:
        (a.output / "parts").mkdir(parents=True, exist_ok=True)
    with (receipts / "budget.lock").open("a") as lock:
        if a.render:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assigned = sum(read_spend(receipts).values(), Decimal("0"))
        reserve = compute_bound(a.gpu, a.cores, a.ram, a.timeout + 65)
        if reserve + assigned > LIMIT:
            raise SystemExit("Insufficient budget for the proposed timeout")
        full = chunks(a.shot)
        if a.starts and not set(a.starts) <= set(lo for lo, hi in full):
            ap.error("Select from " + str(full))
        ready = accepted(a.output, a.shot)
        pending = [
            (lo, hi) for lo, hi in full if (not a.starts or lo in a.starts) and lo not in ready
        ]
        if not pending:
            raise SystemExit("Already complete")
        if any(i in ready for lo, hi in pending for i in range(lo, hi + 1)):
            raise ValueError("Overlap")
        raw = pack(a.shot, a.work)
        options = dict(
            shot=a.shot,
            segments=pending,
            spp=a.samples,
            gpu=a.gpu,
            cores=a.cores,
            ram=a.ram,
            timeout=a.timeout,
            reserved=str(reserve),
            prior=str(assigned),
            bytes=len(raw),
            sha256=hashlib.sha256(raw).hexdigest(),
            start=datetime.now(UTC).isoformat(),
        )
        if a.retake:
            options["retake"] = a.retake
        print(json.dumps(options), flush=True)
        if not a.render:
            print("Offline validation only")
            return

        def timeout(*args):
            raise TimeoutError("Client expired")

        signal.signal(signal.SIGALRM, timeout)
        t = time.monotonic()
        with (receipts / f"render-{a.shot}-{time.time_ns()}.jsonl").open("x") as journal:

            def log(row):
                text = json.dumps(dict(wall=round(time.monotonic() - t, 3), **row))
                print(text, file=journal, flush=True)
                if not any(k in row for k in ["app_id", "sandbox_id", "received"]) and (
                    "frame" not in row or row["frame"] % 10 == 0 or row["frame"] < 4
                ):
                    print(text, flush=True)

            log(options)
            signal.alarm(a.timeout + 160)
            try:
                submit(a, raw, pending, log)
            finally:
                signal.alarm(0)
        print(
            "Reserved or elapsed upper estimate USD", sum(read_spend(receipts).values()), flush=True
        )


if __name__ == "__main__":
    main()
