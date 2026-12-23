"""Portable, camera-independent review of the three baked FK results."""

import argparse
from pathlib import Path
import json
import numpy as np

from assess import evaluate
from plant import gaps
from joints import mul, point
from motion_guide import CAST


def encode(t, soles):
    centre = t.at("Skull", 1)
    face = t.R["Skull"]
    atlas = [t.at(k) for k in ("Pelvis", "Lumbar", "Chest", "Neck", "Skull")]
    atlas += [centre, centre + mul(face, [0.0, -0.141, 0.013])]
    for tag in (".L", ".R"):
        ankle = t.at("Foot" + tag)
        shoe = t.R["Foot" + tag]
        v = soles[t.who + tag]
        # Actual toe and heel vertices, in the lowest 12 mm of the sole.
        surface = v[v[:, 2] < v[:, 2].min() + 0.012]
        toe, heel = [surface[j] for j in (surface[:, 1].argmin(), surface[:, 1].argmax())]
        atlas.extend([t.at(k + tag) for k in ("Arm", "Forearm", "Wrist")])
        atlas.append(t.at("Finger.3.3" + tag, 1))
        atlas.extend([t.at(k + tag) for k in ("Thigh", "Shin", "Foot")])
        atlas.extend([ankle + mul(shoe, toe), ankle + mul(shoe, heel)])
    if t.shot == "23":
        local = np.linalg.inv(t.world) @ t.case
        for p in [
            [0.0, 0.0, 0.0],
            [-0.207, 0.0, -0.079],
            [0.207, 0.0, -0.079],
            [0.207, 0.0, -0.377],
            [-0.207, 0.0, -0.377],
        ]:
            atlas.append(point(local, p))
    positions = np.stack(atlas, 1)
    coords = np.stack([-positions[..., 1], positions[..., 0], positions[..., 2]], axis=2)
    return dict(
        p=np.rint(coords * 1000).astype(int).tolist(),
        ground=(gaps(t, soles).T < 0.003).astype(int).tolist(),
    )


def export(work, dest):
    report, sequences = evaluate(work, work)
    with np.load(work / "soles.npz") as z:
        soles = dict(z)
    payload = {}
    for label, triplet in sequences.items():
        a = triplet[0]
        path = np.linalg.norm(a.world[:, :2, 3] - a.world[0, :2, 3], axis=1)
        row = report[label]
        payload[label] = dict(
            travel=np.rint(path * 1000).astype(int).tolist(),
            takes=[encode(t, soles) for t in triplet],
            wrist=row["control_to_hybrid_mean_max_mm"]["Wrist"][0],
            peaks=[
                [row[variant][k]["peak_deg_per_frame"] for k in ("upper_arm", "shin")]
                for variant in ("original", "control", "hybrid")
            ],
        )
    template = Path(__file__).with_name("rig_view.template").read_text()
    dest.write_text(
        template.replace(
            "__POSE_DATA__", json.dumps(payload, separators=(",", ":"), allow_nan=False)
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    args = p.parse_args()
    export(args.work, args.dest)
