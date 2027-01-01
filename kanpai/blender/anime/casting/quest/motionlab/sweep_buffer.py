"""Opt-in RAM buffer for silent intermediate prints on a small local disk.

'hold' runs in the foreground, creating private POSIX pipes in the print
directories you specify. Renderers always write the JSON. Only after an
exact round trip may a chunk's picture stay in RAM. 'stage' materializes
checked pairs for the editor. A receipt does not replace the video. Keep
the holder alive until the master and the comparison are both verified.
"""

from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import stat
import sys

CHANNEL = ".sweep-write"
RETURN = ".sweep-return"
LIMIT = 12 * 1024**2
PATHS = ("", "pickups", "inserts/pickups")
PATTERN = "*-???-???.json"


def private(path):
    status = path.lstat()
    if not stat.S_ISDIR(status.st_mode) or status.st_uid != os.getuid() or status.st_mode & 0o077:
        raise PermissionError(f"Use a private print directory: {path}")


def pipe(stack, path, flags):
    status = path.lstat()
    if not stat.S_ISFIFO(status.st_mode) or status.st_uid != os.getuid() or status.st_mode & 0o077:
        raise PermissionError("Unexpected owner or mode on print pipe")
    fd = os.open(path, flags | os.O_NONBLOCK | os.O_NOFOLLOW)
    stack.callback(os.close, fd)
    if not os.path.samestat(os.fstat(fd), status):
        raise PermissionError("Print pipe changed")
    return fd


def send(fd, data):
    from select import select

    view = memoryview(data)
    while view:
        if not select([], [fd], [], 30)[1]:
            raise TimeoutError("Print writer timed out")
        n = os.write(fd, view)
        if not n:
            raise BrokenPipeError("Print holder closed")
        view = view[n:]


def read(fd, size):
    from select import select

    if not 0 <= size <= LIMIT:
        raise ValueError("Unexpected print size")
    data = bytearray()
    while len(data) < size:
        if not select([fd], [], [], 30)[0]:
            raise TimeoutError("Print reader timed out")
        chunk = os.read(fd, size - len(data))
        if not chunk:
            raise BrokenPipeError("Print pipe closed")
        data.extend(chunk)
    return bytes(data)


def request(folder, key, data=b""):
    """Transfer an immutable chunk by SHA-256. No paths or commands in the stream."""
    import fcntl

    private(folder)
    raw = bytes.fromhex(key)
    if len(raw) != 32 or len(data) > LIMIT:
        raise ValueError("Invalid print")
    with ExitStack() as stack:
        writer = pipe(stack, folder / CHANNEL, os.O_WRONLY)
        fcntl.flock(writer, fcntl.LOCK_EX)
        reader = pipe(stack, folder / RETURN, os.O_RDWR)
        send(writer, len(data).to_bytes(4, "big") + raw)
        send(writer, data)
        result = read(reader, int.from_bytes(read(reader, 4), "big"))
    if not result or sha256(result).digest() != raw:
        raise ValueError("No verified video in the print buffer")
    return result


def receive(reader, store, capacity):
    size = int.from_bytes(read(reader, 4), "big")
    key = read(reader, 32)
    if size:
        data = read(reader, size)
        if sha256(data).digest() != key:
            raise ValueError("Damaged chunk")
        used = sum(map(len, store.values()))
        if key not in store and used + size <= capacity:
            store[key] = data
            print("BUFFER", len(store), used + size, key.hex()[:12], flush=True)
    return store.get(key, b"")


def hold(folders, capacity):
    from select import select

    # No eviction. A full buffer sends an empty reply to trigger disk fallback.
    if not folders or capacity < 1:
        raise ValueError("Choose a directory and a positive memory budget")
    store = {}
    with ExitStack() as stack:
        readers = {}
        for folder in folders:
            private(folder)
            for path in (folder / CHANNEL, folder / RETURN):
                os.mkfifo(path, 0o600)
            readers[pipe(stack, folder / CHANNEL, os.O_RDWR)] = folder / RETURN
        print("READY", len(folders), capacity, flush=True)
        while True:
            for fd in select(list(readers), [], [])[0]:
                try:
                    result = receive(fd, store, capacity)
                    with ExitStack() as reply:
                        writer = pipe(reply, readers[fd], os.O_WRONLY)
                        send(writer, len(result).to_bytes(4, "big"))
                        send(writer, result)
                except (ValueError, OSError) as exc:
                    print("Print buffer:", exc, file=sys.stderr, flush=True)


def offer(preview, destination, info):
    folder = destination.parent
    if not (folder / CHANNEL).is_fifo() or info["bytes"] > LIMIT:
        return False
    try:
        source = preview.read_bytes()
        echoed = request(folder, info["sha256"], source)
        return echoed == source and len(source) == info["bytes"]
    except (ValueError, OSError) as exc:
        print("Print buffer unavailable, keeping this batch on disk:", exc, flush=True)
        return False


def retrieve(receipt, info):
    if info.get("scratch") != "ram-v1":
        raise ValueError(f"No in-memory print for {receipt.name}")
    data = request(receipt.parent, info["sha256"])
    if len(data) != info["bytes"]:
        raise ValueError("Wrong print size")
    return data


def publish(preview, dest, info):
    """Persist a normal MP4 unless an active local holder verified the new print."""
    import shutil

    receipt = dest.with_suffix(".json")
    if dest.exists() or receipt.exists():
        raise FileExistsError(dest)
    if offer(preview, dest, info):
        stored = dict(info, scratch="ram-v1")
        print("SWEEP buffered", info["id"], info["bytes"], flush=True)
    else:
        with preview.open("rb") as src, dest.open("xb") as output:
            shutil.copyfileobj(src, output)
        stored = info
    with receipt.open("x") as out:
        json.dump(stored, out)
        out.write("\n")


def inspect_existing(path, check, *args):
    """Apply exactly the same resume checks to disk and memory."""
    import tempfile

    if path.is_file():
        return check(path, *args)
    receipt = path.with_suffix(".json")
    if not receipt.is_file():
        return None
    with tempfile.TemporaryDirectory() as work:
        dst = Path(work)
        restore(receipt, dst)
        return check(dst / path.name, *args)


def restore(receipt, dest):
    """Write exactly one fresh, verified pair. Also work with disk prints."""
    info = json.loads(receipt.read_bytes())
    if info["id"] != receipt.stem or info["shot"] != receipt.stem.split("-")[0]:
        raise ValueError("Wrong receipt")
    path = receipt.with_suffix(".mp4")
    data = path.read_bytes() if path.is_file() else retrieve(receipt, info)
    if len(data) != info["bytes"] or sha256(data).hexdigest() != info["sha256"]:
        raise ValueError("Wrong video")
    dest.mkdir(parents=True, exist_ok=True)
    if (dest / receipt.name).exists() or (dest / path.name).exists():
        raise FileExistsError(dest / path.name)
    with (dest / path.name).open("xb") as f:
        f.write(data)
    info.pop("scratch", None)
    with (dest / receipt.name).open("x") as f:
        json.dump(info, f)
        f.write("\n")
    return len(data)


def full_take(folder, shot, length):
    """Reject missing or overlapping pieces before replacing an entire cut."""
    paths = sorted(folder.glob(f"{shot}-???-???.json"))
    last = 0
    for path in paths:
        row = json.loads(path.read_bytes())
        lo, hi = row["lo"], row["hi"]
        if (
            row["shot"] != shot
            or row["id"] != f"{shot}-{lo:03}-{hi:03}"
            or row["id"] != path.stem
            or not last + 1 == lo <= hi <= length
        ):
            raise ValueError((shot, "Check the complete replacement"))
        last = hi
    if last != length:
        raise ValueError((shot, "Incomplete replacement"))
    return paths


def stage(folder, dest, extra=None, shots=None, *, retakes=None, replace=()):
    if bool(retakes) != bool(replace):
        raise ValueError("Name the replacement takes and their source together")
    revised = {}
    if replace:
        from cut_motion import LENGTH

        revised = {
            key: full_take(retakes, key, LENGTH[key])
            for key in replace
            if not shots or key in shots
        }
    if dest.exists():
        raise FileExistsError(dest)
    dest.mkdir(parents=True, mode=0o700)
    count = total = 0
    for sub in PATHS:
        sources = list(sorted((folder / sub).glob(PATTERN)))
        if extra and not sub:
            # A separate renderer may keep only new, unedited native takes.
            sources += sorted(p for p in extra.glob(PATTERN) if not (folder / p.name).exists())
        if revised:
            sources = [p for p in sources if p.stem.split("-")[0] not in revised]
            if not sub:
                sources.extend(p for batch in revised.values() for p in batch)
        for src in sources:
            if shots and src.stem.split("-")[0] not in shots:
                continue
            total += restore(src, dest / sub)
            count += 1
    print("VERIFIED PRINTS", count, total, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    commands = ap.add_subparsers(dest="mode", required=True)
    listen = commands.add_parser("hold")
    listen.add_argument("folders", nargs="+", type=Path)
    listen.add_argument("--mib", type=int, default=96)
    copy = commands.add_parser("stage")
    copy.add_argument("folder", type=Path)
    copy.add_argument("dest", type=Path)
    copy.add_argument("--extra", type=Path)
    copy.add_argument("--shots", nargs="+")
    copy.add_argument("--retakes", type=Path)
    copy.add_argument("--replace", nargs="+", default=[])
    a = ap.parse_args()
    if a.mode == "stage":
        stage(a.folder, a.dest, a.extra, a.shots, retakes=a.retakes, replace=a.replace)
    else:
        try:
            hold(a.folders, a.mib * 1024**2)
        except KeyboardInterrupt:
            print("Closed temporary print buffer.")
