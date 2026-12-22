"""Read the pinned Handcraft GLB and fit its palm-local rays to Casting hands.

Only signed angular motion is transferred. The wrist, knuckle origins and
segment lengths belong to the target. No finger layer on a constrained grip.
"""

import argparse
from pathlib import Path
import sys
import json
import struct
import numpy as np

from sources import verify

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from handpose import Hand
from sizing import CHART

FPS = 25


class Bank:
    def __init__(self, folder):
        library = folder / "library"
        book = json.loads((library / "catalog.json").read_bytes())
        self.mask = json.loads((library / "bindings.json").read_bytes())["masks"]
        self.takes = {take["id"]: take for take in book["takes"]}
        self.hz = book["rate"]
        raw = (library / "hands.glb").read_bytes()
        magic, version, size, n, tag = struct.unpack_from("<4sIII4s", raw, 0)
        if (magic, version, size, tag) != (b"glTF", 2, len(raw), b"JSON"):
            raise ValueError("GLB header")
        self.data = json.loads(raw[20 : 20 + n])
        nbin, fmt = struct.unpack_from("<I4s", raw, 20 + n)
        self.blob = memoryview(raw)[28 + n :]
        if fmt != b"BIN\0" or len(self.blob) != nbin:
            raise ValueError("GLB buffer")
        self.actions = {act["name"]: act for act in self.data["animations"]}

    def read(self, idx, kind, width):
        item = self.data["accessors"][idx]
        view = self.data["bufferViews"][item["bufferView"]]
        count = item["count"]
        if (
            item["type"] != kind
            or item["componentType"] != 5126
            or "sparse" in item
            or view["buffer"] != 0
            or view.get("byteStride", 4 * width) != 4 * width
        ):
            raise ValueError("Unexpected accessor layout")
        pos = view.get("byteOffset", 0) + item.get("byteOffset", 0)
        values = np.frombuffer(self.blob, "<f4", count * width, pos)
        return values.reshape(count, width).astype(float)

    def directions(self, action, side):
        from scipy.spatial.transform import Rotation, Slerp

        take = self.takes[action]
        clip = self.actions[take["handClips"][side]]
        seconds = (take["frames"] - 1) / self.hz
        timeline = np.arange(round(seconds * FPS) + 1) / FPS
        tracks = {}
        for c in clip["channels"]:
            target = c["target"]
            s = clip["samplers"][c["sampler"]]
            name = self.data["nodes"][target["node"]]["name"]
            if name in tracks or target["path"] != "rotation" or s["interpolation"] != "LINEAR":
                raise ValueError((name, action))
            ts = self.read(s["input"], "SCALAR", 1)[:, 0]
            q = self.read(s["output"], "VEC4", 4)
            if not np.isclose(ts[0], 0) or not np.isclose(ts[-1], seconds):
                raise ValueError(f"Source timing in {name}")
            tracks[name] = Slerp(ts, Rotation.from_quat(q))(
                timeline.clip(ts[0], ts[-1])
            ).as_matrix()
        if set(tracks) != set(self.mask[side]) or len(tracks) != 15:
            raise ValueError("Missing or unknown digit")
        ordered = np.stack([tracks[k] for k in self.mask[side]], axis=1).reshape(-1, 5, 3, 3, 3)
        # Compose the three local phalanges before using the +X shaft axis.
        for j in (1, 2):
            ordered[:, :, j] = ordered[:, :, j - 1] @ ordered[:, :, j]
        rays = ordered[..., 0][:, [4, 0, 1, 2, 3]]
        # +X fingertip, +Y thumb, +Z palm on L / dorsal on R.
        return rays[:, :, :, [2, 0, 1]] * [-1.0, -1.0, 1.0]


def fit(who, side, rays):
    h = Hand(who, 1 if side == "l" else -1, "Handcraft", len(rays))
    lengths = np.linalg.norm(np.diff(h.p, axis=1), axis=-1)
    h.paths = np.broadcast_to(h.p, (len(rays), 5, 4, 3)).copy()
    h.paths[:, :, 1:] = h.paths[:, :, :1] + np.cumsum(rays * lengths[None, :, :, None], axis=2)
    h.basis = np.broadcast_to(np.eye(3), (len(rays), 3, 3))
    return h


def compile_bank(inputs, work):
    bank = Bank(inputs)
    if len(bank.takes) != 64 or bank.hz != 60:
        raise ValueError("Wrong catalog")
    work.mkdir(parents=True, exist_ok=True)
    report = {}
    max_drift = 0.0
    for key, take in bank.takes.items():
        tracks = {}
        for side in ("l", "r"):
            rays = bank.directions(key, side)
            if not np.isfinite(rays).all() or not np.allclose(np.linalg.norm(rays, axis=3), 1.0):
                raise ValueError(f"Invalid directions {key}")
            tracks[side] = rays.astype("<f4")
            for who in CHART:
                hand = fit(who, side, tracks[side].astype(float))
                target = np.linalg.norm(np.diff(hand.p, axis=1), axis=-1)
                actual = np.linalg.norm(np.diff(hand.paths, axis=2), axis=-1)
                max_drift = max(max_drift, float(abs(actual - target).max()))
        np.savez(work / (key + ".npz"), **tracks)
        report[key] = {
            "frames": len(rays),
            "source_frames": take["frames"],
            "events": [[round(e["frame"] * FPS / bank.hz), e["label"]] for e in take["events"]],
        }
    if max_drift > 1e-7:
        raise ValueError("Hand length changed")
    output = dict(
        actions=len(report),
        actors=list(CHART),
        source_fps=bank.hz,
        fps=FPS,
        hand_tracks=2 * len(report),
        max_segment_drift_m=max_drift,
        clips=report,
    )
    (work / "catalog.json").write_text(json.dumps(output, indent=2) + "\n")
    print(len(report), "actions", 2 * len(report) * len(CHART), "fits", max_drift, "m")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("cache", type=Path)
    p.add_argument("work", type=Path)
    a = p.parse_args()
    compile_bank(verify(a.cache, only=["handcraft"])["handcraft"], a.work / "hands")
