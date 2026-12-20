"""Shared physical rest skeleton for skinning, IK and contact validation."""

from pathlib import Path
import numpy as np
from sizing import CHART

DATA = np.load(Path(__file__).resolve().parent / "data" / "fit.npz", allow_pickle=False)


def side(sign):
    return ".L" if sign == 1 else ".R"


def bones(who, add):
    c = CHART[who]
    fingers = dict(zip(DATA["joints"], DATA[who + "_fingers"]))
    p = c.pelvis
    add("Pelvis", p, p + 0.433 * (c.waist - p))
    add("Lumbar", p + 0.433 * (c.waist - p), 0.69 * c.waist + 0.31 * c.chest, "Pelvis")
    add("Chest", 0.69 * c.waist + 0.31 * c.chest, c.nape, "Lumbar")
    add("Neck", c.nape, c.pivot, "Chest")
    add("Skull", c.pivot, c.head, "Neck")
    for s in [1, -1]:
        tag = side(s)
        flip = np.array([s, 1.0, 1.0])
        a, e, w, hip, knee, ankle = [
            q * flip for q in (c.shoulder, c.elbow, c.wrist, c.hip, c.knee, c.ankle)
        ]
        mid = e + (w - e) * 0.534
        add("Clavicle" + tag, c.nape + [s * 0.44 * c.neck, 0, 17], a, "Chest")
        add("Arm" + tag, a, e, "Clavicle" + tag)
        add("Forearm" + tag, e, mid, "Arm" + tag)
        add("Twist" + tag, mid, w, "Forearm" + tag)
        add("Wrist" + tag, w, fingers["Finger.3.1" + tag][0], "Twist" + tag)
        for j in range(1, 6):
            par = "Wrist" + tag
            for i in range(1, 4):
                name = f"Finger.{j}.{i}" + tag
                add(name, *fingers[name], par)
                par = name
        add("Thigh" + tag, hip, knee, "Pelvis")
        add("Shin" + tag, knee, ankle, "Thigh" + tag)
        add(
            "Foot" + tag,
            ankle,
            ankle + [s * 9.0, c.palm * 0.832, (c.floor - ankle[2]) * 0.63],
            "Shin" + tag,
        )
