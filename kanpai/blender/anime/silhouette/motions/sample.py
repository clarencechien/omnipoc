"""Read the independently published, motion-only UAL glTFs. No external data URIs."""

import struct, json, hashlib
import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CLIPS = json.loads((ROOT / "clips.json").read_text())


def track(local, seconds, values, frames, key):
    if len(seconds) == 1:
        local[key] = np.repeat(values, len(frames), axis=0)
        return
    end = np.searchsorted(seconds, frames, side="right").clip(1, len(seconds) - 1)
    a, b = values[end - 1], values[end]
    t = ((frames - seconds[end - 1]) / (seconds[end] - seconds[end - 1])).clip(0, 1)[:, None]
    if key == "rotation":
        cos = (a * b).sum(-1, keepdims=True)
        b = np.where(cos < 0, -b, b)
        theta = np.arccos(np.abs(cos).clip(0, 1))
        q = np.where(
            theta < 1.0e-4,
            a * (1 - t) + b * t,
            (a * np.sin((1 - t) * theta) + b * np.sin(t * theta)) / np.maximum(np.sin(theta), 1.0e-10),
        )
        local[key] = q / np.linalg.norm(q, axis=-1, keepdims=True)
    else:
        local[key] = a + (b - a) * t


def read(name, times=None):
    spec = next(c for c in CLIPS if c["file"] == name + ".glb")
    buf = (ROOT / spec["file"]).read_bytes()
    assert hashlib.sha256(buf).hexdigest() == spec["sha256"]
    magic, version, size, n, kind = struct.unpack_from("<4s4I", buf)
    assert (magic, version, size, kind) == (b"glTF", 2, len(buf), 0x4E4F534A)
    d = json.loads(buf[20 : n + 20])
    assert struct.unpack_from("<I", buf, n + 24)[0] == 0x004E4942

    def array(ix):
        a = d["accessors"][ix]
        v = d["bufferViews"][a["bufferView"]]
        assert a["componentType"] == 5126 and v["buffer"] == 0 and not v.get("byteStride")
        start = n + 28 + v.get("byteOffset", 0) + a.get("byteOffset", 0)
        cols = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
        return (
            np.frombuffer(buf, "<f4", count=a["count"] * cols, offset=start)
            .reshape(-1, cols)
            .astype("d")
        )

    anim = d["animations"][0]
    length = max(array(s["input"])[-1, 0] for s in anim["samplers"])
    frames = np.linspace(0, length, round(length * 30) + 1) if times is None else np.array(times)
    nodes = d["nodes"]
    local = [{} for _ in nodes]
    for channel in anim["channels"]:
        smp = anim["samplers"][channel["sampler"]]
        assert smp["interpolation"] == "LINEAR"
        target = channel["target"]
        track(
            local[target["node"]],
            array(smp["input"])[:, 0],
            array(smp["output"]),
            frames,
            target["path"],
        )
    poses = {}

    def visit(i, p):
        node = nodes[i]

        def get(key, base):
            return local[i].get(key, np.tile(node.get(key, base), (len(frames), 1)))

        x, y, z, w = get("rotation", [0, 0, 0, 1]).T
        mat = np.tile(np.eye(4), (len(frames), 1, 1))
        rot = np.array(
            [
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (y * x + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (z * x - y * w), 2 * (z * y + x * w), 1 - 2 * (x * x + y * y)],
            ]
        )
        mat[:, :3, :3] = rot.transpose(2, 0, 1) * get("scale", [1, 1, 1])[:, None, :]
        mat[:, :3, 3] = get("translation", [0, 0, 0])
        global_pose = p @ mat
        poses[node["name"]] = global_pose
        for child in node.get("children", []):
            visit(child, global_pose)

    for node in d["scenes"][0]["nodes"]:
        visit(node, np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]]))
    return frames, poses
