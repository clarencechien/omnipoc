"""Export both 28d arm takes for the offline joint inspector. Positions in mm."""

import argparse
import json
from pathlib import Path

import numpy as np

from toast_acting import ACCENT, START, acting
from toast_audit import sample
from handpose import STEIN_RADIUS, post_size
from joints import mul, point

NAMES = dict(Bob="短髮", Junior="後輩", Pony="馬尾", Lead="主角", Senior="前輩", Host="店長")


def pack(t):
    (tag,) = t.props
    other = ".L" if tag == ".R" else ".R"
    head = t.at("Skull", 1)
    vertices = [t.at(k) for k in ("Pelvis", "Chest", "Neck")]
    vertices.extend([head, head + mul(t.R["Skull"], [0, -0.112, 0])])
    for side in (tag, other):
        vertices.extend(t.at(k + side) for k in ("Clavicle", "Arm", "Forearm", "Wrist"))
        vertices.append(t.at("Wrist" + side, 1))
    # 15 is the shoulder at its rest position in the moving ribcage.
    vertices.append(vertices[5] + mul(t.R["Chest"], t.bone("Clavicle" + tag)))
    for i in range(1, 6):
        finger = "Finger." + str(i) + "."
        vertices.extend(t.at(finger + str(j) + tag) for j in range(1, 4))
        vertices.append(t.at(finger + "3" + tag, 1))
    _, height, span = post_size(t.who)
    offset = (STEIN_RADIUS + span) * (1 if tag == ".R" else -1)
    for z in (-1, 1):
        for x in (0, offset):
            h = height if not x else max(89, height + 21.2)
            vertices.append(point(t.props[tag], np.array([x, 0, z * h]) * 0.001))
    # One fixed origin for all frames and both takes.
    data = np.stack(vertices, axis=1)
    data -= np.array([0.0, -0.218, np.median(head[:, 2]) - 0.195])
    if data.shape != (t.F, 40, 3) or not np.isfinite(data).all():
        raise ValueError(t.who)
    stats = sample(t, tag)
    values = np.stack(
        [stats[k] for k in ("shoulder_rise_mm", "elbow_flex_deg", "wrist_bend_deg")], 1
    )
    return dict(p=np.rint(data * 1000).astype(int).tolist(), m=np.round(values, 1).tolist())


def export(work, dest):
    payload = {}
    for n, cn in NAMES.items():
        t = acting(work, n)
        payload[n] = dict(
            name=cn,
            side=1 if ".L" in t.props else -1,
            accent=ACCENT[n],
            first=ACCENT[n] + START[n],
            takes=[pack(acting(work, n, improved=False)), pack(t)],
        )
    html = Path(__file__).with_suffix(".template").read_text()
    dest.write_text(
        html.replace(
            "__POSE_DATA__",
            json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    a = p.parse_args()
    export(a.work, a.dest)
