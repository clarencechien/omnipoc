"""Budgeted five-second Cycles test. No persistent app or volume is deployed.

Uses Modal's standard token discovery. Only explicit model and script files
cross the network, with the soundtrack muxed locally after the GPU stops.
"""

import io
import os
from pathlib import Path
import zipfile

# The v1 Sandbox stream is available over Modal’s public API endpoint.
os.environ.setdefault("MODAL_SANDBOX_V2", "false")
import modal


def blender_image():
    # Same Blender minor/patch release as the CPU build in this project.
    # The upstream archive also contains the OptiX kernels and OIDN.
    return (
        modal.Image.debian_slim(python_version="3.12")
        .apt_install(
            "xz-utils",
            "ca-certificates",
            "curl",
            "g++",
            "ffmpeg",
            "libgl1",
            "libegl1",
            "libsm6",
            "libx11-6",
            "libxi6",
            "libxext6",
            "libxrender1",
            "libxrandr2",
            "libxfixes3",
            "libxcursor1",
            "libxinerama1",
            "libxxf86vm1",
            "libfontconfig1",
            "libxkbcommon0",
            "libwayland-client0",
            "libgomp1",
        )
        .run_commands("; ".join("""set -eu
cd /tmp
base=https://download.blender.org/release/Blender4.3
tarball=blender-4.3.2-linux-x64.tar.xz
curl --max-time 40 -fsSL --retry 1 "$base/blender-4.3.2.sha256" -o blender.sha256
curl --max-time 210 -fsSL --retry 1 "$base/$tarball" -o "$tarball"
grep " $tarball$" blender.sha256 | sha256sum -c -
mkdir /opt/blender
tar xJf "$tarball" --strip-components=1 -C /opt/blender
/opt/blender/blender --version | head -1
test -x /opt/blender/blender
rm -f "$tarball" blender.sha256""".splitlines()))
    )


def package():
    """Construct a small, auditable input with no music, VCS or local caches."""
    root = Path(__file__).resolve().parents[1]
    modules = """
        actor armscye blocks bones contact cuts deform drape eyewear face groom3 izakaya
        joints lasts needle performer shapes sizing studio suitroom tailor trousers
        wisp study/duet study/five
    """.split()
    paths = ["data/fit.npz", "strand.cpp"] + [m + ".py" for m in modules]
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(paths):
            path = root / name
            if path.resolve(strict=True) != path or not path.is_file():
                raise ValueError(name)
            z.writestr(
                zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)),
                path.read_bytes(),
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=9,
            )
    payload = data.getvalue()
    if len(payload) > 1900 * 1024:
        raise ValueError("Input no longer fits in one small inline message")
    return payload


def render_movie(payload, samples):
    """Generator executed on a single GPU. No external data connections."""
    import collections
    import hashlib
    import io
    import json
    import os
    from pathlib import Path
    import subprocess
    import tempfile
    import time
    import zipfile

    started = time.monotonic()
    yield dict(started=True, payload=hashlib.sha256(payload).hexdigest())
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            archive.extractall(root)
        output = root / "frames"
        env = {
            **os.environ,
            "OMP_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUNBUFFERED": "1",
        }
        cmd = [
            "/opt/blender/blender",
            "-b",
            "--factory-startup",
            "-t",
            "10",
            "--python-exit-code",
            "1",
            "-P",
            str(root / "study/five.py"),
            "--",
            "--work",
            str(root),
            "--out",
            str(output),
            "--gpu",
            "--width",
            "1280",
            "--samples",
            str(samples),
        ]
        # The device name confirms what Cycles selected. Sample GPU load as
        # well, so a CPU fallback is visible without returning hardware IDs.
        stats = root / "load.csv"
        monitor = None
        with stats.open("w") as out:
            try:
                monitor = subprocess.Popen(
                    [
                        "nvidia-smi",
                        "--query-gpu=utilization.gpu,memory.used",
                        "--format=csv,noheader,nounits",
                        "-l",
                        "2",
                    ],
                    stdout=out,
                    stderr=subprocess.DEVNULL,
                )
            except OSError:
                pass
        tail = collections.deque(maxlen=15)
        try:
            with subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                env=env,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=root,
            ) as process:
                for line in process.stdout:
                    line = line.strip()
                    if line.startswith("STUDY "):
                        yield json.loads(line[6:])
                    elif line.startswith(("GUIDES ", "Baked rig ")):
                        yield dict(setup=line)
                    elif line and not line.startswith("Fra:"):
                        tail.append(line[:370])
                if process.wait():
                    raise RuntimeError("Blender exited without the full take\n" + "\n".join(tail))
        finally:
            if monitor is not None:
                monitor.terminate()
                monitor.wait()
        rendered = time.monotonic()
        if monitor is not None:
            readings = []
            for line in stats.read_text().splitlines():
                pair = [p.strip() for p in line.split(",")]
                if len(pair) == 2 and all(p.isdigit() for p in pair):
                    readings.append(tuple(map(int, pair)))
            if readings:
                yield dict(
                    gpu_observations=len(readings),
                    active_observations=sum(p[0] > 0 for p in readings),
                    peak_load=max(p[0] for p in readings),
                    peak_used_mib=max(p[1] for p in readings),
                )
        movie = root / "picture.mp4"
        if len(list(output.glob("*.png"))) != 125:
            raise RuntimeError("Missing exposures")
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-nostdin",
                "-framerate",
                "25",
                "-start_number",
                "1",
                "-i",
                str(output / "%03d.png"),
                "-frames:v",
                "125",
                "-an",
                "-vf",
                "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1",
                "-color_range",
                "tv",
                "-colorspace",
                "bt709",
                "-color_trc",
                "bt709",
                "-color_primaries",
                "bt709",
                "-c:v",
                "libx264",
                "-preset",
                "slow",
                "-crf",
                "16.5",
                "-maxrate",
                "4800k",
                "-bufsize",
                "2600k",
                "-threads",
                "10",
                "-force_key_frames",
                "1.6",
                "-movflags",
                "+faststart",
                "-video_track_timescale",
                "12800",
                str(movie),
            ],
            check=True,
        )
        data = movie.read_bytes()
        yield dict(
            render_s=round(rendered - started, 3),
            job_s=round(time.monotonic() - started, 3),
            size=len(data),
            sha256=hashlib.sha256(data).hexdigest(),
        )
        # Keep even large encodes off a separate blob store.
        for off in range(0, len(data), 512 * 1024):
            yield data[off : off + 512 * 1024]


def protect(data, password, *, decode=False):
    """Keep the movie private in retained Sandbox stdout logs.

    OpenSSL gets its temporary passphrase over stdin. Neither the passphrase
    nor the source archive is written to the job log or the command line.
    """
    import subprocess
    import tempfile

    with tempfile.NamedTemporaryFile() as f:
        f.write(data)
        f.flush()
        return subprocess.run(
            [
                "openssl",
                "enc",
                "-aes-256-ctr",
                "-pbkdf2",
                "-iter",
                "150000",
                "-md",
                "sha256",
                "-d" if decode else "-e",
                "-pass",
                "stdin",
                "-in",
                f.name,
            ],
            input=password + b"\n",
            capture_output=True,
            check=True,
        ).stdout


def worker(samples, length):
    import sys

    def report(obj):
        import json

        print("REPORT " + json.dumps(obj), flush=True)

    password = sys.stdin.buffer.read(64)
    data = sys.stdin.buffer.read(length)
    if len(password) != 64 or len(data) != length:
        raise RuntimeError("Missing input")
    out = bytearray()
    if samples:
        for entry in render_movie(data, samples):
            if isinstance(entry, bytes):
                out.extend(entry)
            else:
                report(entry)
    else:
        out.extend(data * 2)
        report({"echo": len(out)})
    send_output(out, password)


def send_output(out, password):
    """One authenticated round trip. Only the transfer thread may read stdin."""
    import base64
    import hashlib
    import json
    import os
    import select
    import sys
    import time

    def emit(text):
        packet = (text + "\n").encode("ascii")
        if len(packet) > 4096 or os.write(1, packet) != len(packet):
            raise RuntimeError("Short output record")

    def report(obj):
        emit("REPORT " + json.dumps(obj))

    sealed = protect(out, password)
    report({"transferring": len(sealed)})
    # Sandbox stdout is rate-limited. Keep every chunk in one atomic
    # write below 2 KiB, then wait for the client's list of missing parts.
    size = 1440
    count = (len(sealed) + size - 1) // size
    for start in range(0, count, 96):
        end = min(count, start + 96)
        todo = list(range(start, end))
        for attempt in range(8):
            for i in todo:
                chunk = sealed[i * size : (i + 1) * size]
                sig = hashlib.sha256(chunk).hexdigest()[:24]
                emit(f"CHUNK {i} {sig} " + base64.b64encode(chunk).decode("ascii"))
                time.sleep(0.149)
            for _ in range(6):
                emit(f"CHECK {start} {end} {attempt}")
                if not select.select([sys.stdin], [], [], 6)[0]:
                    continue
                answer = sys.stdin.buffer.readline(4096)
                if not answer:
                    raise RuntimeError("Missing client")
                index, turn, missing = json.loads(answer)
                if (index, turn) != (start, attempt):
                    continue
                if len(missing) > end - start or not all(start <= i < end for i in missing):
                    raise RuntimeError("Invalid retransmission request")
                todo = missing
                break
            else:
                raise TimeoutError("No transfer acknowledgement")
            if not todo:
                break
        else:
            raise RuntimeError("Too many missing pieces")
    report({"delivered": hashlib.sha256(out).hexdigest()})


def receive(sb, write, simulate_loss=False, *, accept=None):
    """Use authenticated Modal stdin for acknowledgements, never log media."""
    import base64
    import binascii
    import hashlib
    import json

    parts = {}
    receipt = None
    faults = {1, 257, 792} if simulate_loss else set()
    for line in sb.stdout:
        if line.startswith("REPORT "):
            record = json.loads(line[7:])
            write(record)
            if "delivered" in record:
                receipt = record["delivered"]
                if accept is not None:
                    accept(b"".join(parts[i] for i in sorted(parts)), receipt)
                    parts.clear()
                    receipt = None
        elif line.startswith("CHUNK "):
            try:
                _, i, sig, text = line.split()
                i = int(i)
                block = base64.b64decode(text, validate=True)
            except (ValueError, binascii.Error):
                continue
            if not 0 < len(block) <= 1440 or hashlib.sha256(block).hexdigest()[:24] != sig:
                continue
            if i in faults:
                faults.remove(i)
                continue
            parts[i] = block
        elif line.startswith("CHECK "):
            try:
                start, end, attempt = map(int, line.split()[1:])
            except ValueError:
                continue
            if not 0 < end - start <= 96:
                continue
            missing = [i for i in range(start, end) if i not in parts]
            sb.stdin.write((json.dumps([start, attempt, missing]) + "\n").encode("ascii"))
            sb.stdin.drain()
            write(dict(received=sum(map(len, parts.values())), missing=len(missing)))
    return b"".join(parts[i] for i in sorted(parts)), receipt


def execute(app, raw, samples, write):
    import inspect
    import secrets
    import hashlib

    entry = "\n\n".join(inspect.getsource(f) for f in (protect, render_movie, send_output, worker))
    password = secrets.token_hex(32).encode("ascii")
    limits = dict(timeout=2100, gpu="L40S", cpu=(6.0, 6.0), memory=(24576, 24576))
    if not samples:
        limits = dict(timeout=420, cpu=(1.0, 1.0), memory=(512, 512))
    sb = modal.Sandbox.create(
        "python",
        "-u",
        "-c",
        entry + f"\nworker({int(samples)},{len(raw)})\n",
        app=app,
        image=blender_image(),
        block_network=True,
        **limits,
    )
    try:
        write(dict(sandbox_id=sb.object_id))
        sb.stdin.write(password + raw)
        sb.stdin.drain()
        sealed, receipt = receive(sb, write, simulate_loss=not samples)
        sb.wait()
        if sb.returncode:
            error = sb.stderr.read()[-1550:]
            raise RuntimeError(f"Remote process exited with {sb.returncode}\n{error}")
    finally:
        if sb.returncode is None:
            sb.terminate(wait=True)
    result = protect(sealed, password, decode=True)
    if receipt != hashlib.sha256(result).hexdigest():
        raise RuntimeError("Corrupt or missing rendered picture")
    return result


def main():
    import argparse
    import json
    import hashlib
    import signal
    import secrets
    import time

    p = argparse.ArgumentParser(description=__doc__)
    opt = p.add_mutually_exclusive_group()
    opt.add_argument(
        "--render", type=Path, help="Authorize one paid GPU run and write a silent MP4 here"
    )
    opt.add_argument("--io-test", type=Path, help="One paid CPU-only round trip using synthetic bytes")
    p.add_argument("--samples", type=int, choices=range(12, 81), default=48, metavar="12..80")
    args = p.parse_args()
    raw = package()
    print("input", len(raw), hashlib.sha256(raw).hexdigest(), flush=True)
    if not args.render and not args.io_test:
        print("Dry run. No app started.")
        return
    dest = (args.render or args.io_test).resolve()
    journal = dest.with_suffix(".jsonl")
    if (args.render and dest.suffix.lower() != ".mp4") or dest.exists() or journal.exists():
        p.error("Choose an unused .mp4 output and .jsonl log")
    dest.parent.mkdir(exist_ok=True, parents=True)
    app = modal.App("kanpai-five-second-study")
    timeline = []
    end = {}
    started = time.monotonic()
    if args.io_test:
        raw = secrets.token_bytes(len(raw))

    def shutdown(*_):
        raise TimeoutError("Client deadline, closing the ephemeral app")

    signal.signal(signal.SIGALRM, shutdown)
    signal.alarm(2290 if args.render else 535)
    with journal.open("x") as log:

        def write(record):
            entry = json.dumps({"wall_s": round(time.monotonic() - started, 3), **record})
            print(entry, file=log, flush=True)
            if (
                "frame" not in record
                or record["frame"] in (1, 2, 3, 41, 125)
                or record["frame"] % 10 == 0
            ):
                print(entry, flush=True)
            if "frame" in record:
                timeline.append(record["frame"])
            if "sha256" in record:
                end.update(record)

        with app.run():
            samples = args.samples if args.render else 0
            write(dict(app_id=app.app_id, samples=samples))
            result = execute(app, raw, samples, write)
        write(dict(stopped=True))
    signal.alarm(0)
    if args.io_test:
        if result != raw * 2:
            raise RuntimeError("Echo mismatch")
        print("Round trip OK")
        return
    if (
        timeline != list(range(1, 126))
        or end.get("size") != len(result)
        or end.get("sha256") != hashlib.sha256(result).hexdigest()
    ):
        raise RuntimeError("Incomplete result, inspect the journal")
    with dest.open("xb") as fh:
        fh.write(result)


if __name__ == "__main__":
    main()
