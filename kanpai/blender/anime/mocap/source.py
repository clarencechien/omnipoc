"""Extract joint centres from the CMU MotionBuilder BVHs (Z Y X active rotations)."""

import hashlib, json, io
from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parent


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def decode(raw):
    head, body = raw.decode().split("MOTION")
    lines = body.strip().splitlines()
    frame_time = float(lines[1].split()[-1])
    assert abs(frame_time * 120 - 1) < 0.001
    # Skip the conversion's T pose.
    data = np.loadtxt(io.StringIO("\n".join(lines[3:])))
    assert len(data) == int(lines[0].split()[-1]) - 1
    parent = []
    pos = {}
    rot = {}
    col = 3
    for row in head.splitlines():
        a = row.split()
        if not a:
            continue
        if a[0] in ("ROOT", "JOINT", "End"):
            name = a[1]
        if a[0] == "{":
            parent.append(name)
        if a[0] == "}":
            parent.pop()
        if a[0] == "OFFSET":
            v = np.array(a[1:], float)
        if a[0] != "CHANNELS":
            continue
        assert a[-3:] == ["Zrotation", "Yrotation", "Xrotation"]
        z, y, x = np.deg2rad(data[:, col : col + 3]).T
        col += 3
        u, b, c = np.cos([x, y, z])
        i, j, k = np.sin([x, y, z])
        R = np.array(
            [
                [b * c, c * j * i - k * u, c * j * u + k * i],
                [b * k, k * j * i + c * u, k * j * u - c * i],
                [-j, b * i, b * u],
            ]
        ).transpose(2, 0, 1)
        if len(parent) > 1:
            p = parent[-2]
            pos[name] = pos[p] + rot[p] @ v
            rot[name] = rot[p] @ R
        else:
            pos[name] = data[:, :3]
            rot[name] = R
    assert col == data.shape[1]
    # Face Blender -Y. Remove only the constant world heading.
    x = (pos["LeftArm"] - pos["RightArm"]).mean(0)
    x[1] = 0
    x = unit(x)
    m = np.stack([x, np.cross([0, 1, 0], x), [0, 1, 0]])
    scale = 0.40 / np.median(np.linalg.norm(pos["LeftArm"] - pos["RightArm"], axis=1))
    return {
        k: ((v - pos["Hips"][0]) @ m.T * scale).astype("f")
        for k, v in pos.items()
        if k in ("Head", "Spine", "Spine1", "Neck", "Hips")
        or k.endswith(("Arm", "Hand", "Foot", "UpLeg"))
    }


if __name__ == "__main__":
    import sys, urllib.request

    tracks = {}
    manifest = json.loads((D / "clips.json").read_text())
    for clip, row in manifest.items():
        raw = (
            (Path(sys.argv[1]) / (clip + ".bvh")).read_bytes()
            if len(sys.argv) > 1
            else urllib.request.urlopen(row["url"], timeout=60).read()
        )
        assert hashlib.sha256(raw).hexdigest() == row["sha256"]
        for k, p in decode(raw).items():
            tracks[clip + "_" + k] = p
    np.savez_compressed(D / "centres.npz", **tracks)
