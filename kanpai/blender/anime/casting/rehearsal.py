"""Inspect sampled poses in isolation in the studio. All poses are live rig evaluations."""

import sys
from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from performer import bake, check
from blocking import Take
from studio import clear, configure, shoot, key, point
from actor import Actor
from viewer import runway
from joints import point as project


def pose(s, a, kind, az, el, f):
    s.frame_set(f)
    t = a.take
    i = f - 1
    head = t.at("Skull", 1)[i]
    chest = t.at("Chest", 1)[i]
    hip = t.at("Pelvis")[i]
    if kind == "figure":
        h = 2.02 if not t.seated else 1.639
        pos = hip.copy()
        pos[2] = 0.491 * h
        pos[1] -= 0.125
        w = h * 0.706
    elif kind == "face":
        pos = head + [0, -0.071, -0.065]
        w = 0.504
        h = 0.511
    elif kind == "bust":
        pos = head + [0, -0.174, -0.209]
        w = 1.02
        h = 0.891
    elif kind == "shoulder":
        pos = chest + [0, -0.112, -0.107]
        w = 0.843
        h = 0.593
    elif kind == "laps":
        pos = hip + [0, -0.165, 0.083]
        w = 0.801
        h = 0.811
    elif kind == "beer":
        tag = list(t.props)[0]
        sign = 1 if tag == ".R" else -1
        pos = t.props[tag][i, :3, 3] + t.props[tag][i, :3, 0] * sign * 0.047
        w = 0.405
        h = 0.387
    elif kind == "keys":
        pos = np.mean([t.at("Wrist" + tag)[i] for tag in [".L", ".R"]], axis=0)
        pos[1] -= 0.103
        w = 0.513
        h = 0.351
    elif kind in ("L", "R"):
        k = "." + kind
        pos = project(t.D["Wrist" + k][i], t.rest["Wrist" + k][1])
        w = 0.297
        h = 0.283
    elif kind == "legs":
        pos = hip + [0, -0.073, -0.417]
        w = 0.968
        h = 1.114
    else:
        raise ValueError(kind)
    point(s, *pos, az=az, elev=el, scale=max(w, h))
    return w / max(w, h), h / max(w, h)


def run(work, shot, who, width, samples, options):
    s = clear()
    configure(s, samples)
    t = Take(work / "motion", shot, who)
    s.name = shot
    s.frame_end = t.F
    a = Actor(who, shot=shot)
    parts = ["skin", "clothes", "face", "groom"]
    for arg in options:
        if arg == "body":
            parts = parts[:2]
        if arg == "skip":
            parts.remove("clothes")
    a.setup(parts)
    bake(a, t, False)
    check(s, a, [1, t.F // 4, t.F // 2, t.F - 1], False)
    if "dynamic" in options:
        from drape import costume

        costume(s, a, work)
    hair = None
    if "hair" in options:
        from wisp import Hair

        hair = Hair(a, work, trace=True)
    if "close" in options:
        key(s, t.at("Skull", 1)[t.F // 2], a.scale * a.block.zoom * 1000.0)
    else:
        runway(s, a)
    out = work / "rehearse"
    out.mkdir(exist_ok=True, parents=True)
    for p in options:
        if ":" not in p:
            continue
        kind, az, el, f = p.split(":")
        x, y = pose(s, a, kind, float(az), float(el), int(f))
        if hair:
            hair.pose(int(f))
        file = out / (shot + "-" + who + "-" + p.replace(":", "-") + ".jpg")
        shoot(s, file, round(x * width), round(y * width), denoise=samples >= 4)
        print("EXPOSED", file, flush=True)
    if hair:
        hair.dump()


if __name__ == "__main__":
    root, shot, name, w, n, *p = sys.argv[sys.argv.index("--") + 1 :]
    run(Path(root).resolve(), shot, name, int(w), int(n), p)
