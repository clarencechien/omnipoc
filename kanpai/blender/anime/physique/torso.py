"""Posture-dependent rib cage, clavicle, neckline and layered fabric."""

from math import pi
import numpy as np
from frame import gauss, local_pose, pbd, sigmoid, surf
from palms import unit
from stagecraft import name
from cloth720 import coords, write


def block(s, r, p, shirt, skin, stats):
    who = r.name[4:]
    root = shirt.parent
    F = len(p["root"])
    old = coords(shirt).reshape(F, 10, 28, 3)
    female = who in ("Pony", "Bob")
    suit = who in ("Lead", "Junior", "Senior")
    size = {"Lead": 1.0, "Junior": 0.956, "Senior": 1.132, "Host": 1.062, "Bob": 0.908, "Pony": 0.915}[
        who
    ]
    a = np.arange(28) * pi / 14
    ct = np.cos(a)[None, None]
    st = np.sin(a)[None, None]
    idx = np.arange(10)[None, :, None]

    def field(stations):
        return np.array(stations)[None, :, None] * 0.001

    # Ribcage, lumbar indentation, waist and pelvis. Body and jacket have
    # independent profiles. The lateral armholes share the same ring map.
    width = field([180, 179, 161, 140, 170, 187, 184, 157, 72, 51]) * size
    depth = field([123, 119, 109, 98, 120, 124, 108, 92, 67, 54]) * size
    if female:
        width = field([193, 189, 166, 139, 159, 178, 170, 145, 66, 51]) * size
    if who == "Senior":
        depth += field([0, 0, 8, 18, 6, 0, 0, 0, 0, 0])
    levels = field([-99, -69, 27, 165, 299, 370, 414, 443, 472, 489])
    f = np.arange(F)[:, None, None] / s.frame_end
    breath = np.sin(2 * pi * f * 1.46 + ["Lead", "Junior", "Senior", "Host", "Pony", "Bob"].index(who))
    z = levels + np.zeros((F, 10, 28))
    x = ct * width + np.zeros_like(z)
    y = st * depth + (0.014 * gauss(idx - 1, 1.7) - 0.008 * gauss(idx - 4.2, 1.4))
    y = y + 0.0034 * breath * st * gauss(idx - 4, 1.4)
    front = np.maximum(-st, 0)
    # Sternum, paired pectorals and latissimus. Move the upper chest with
    # the rising scapula, preserving space between the neck and the jaw.
    y -= front**3 * gauss(idx - 4.4, 1.05) * gauss(abs(ct) - 0.38, 0.32) * (0.026 if female else 0.012)
    z += gauss(idx - 7.5, 0.88) * (0.012 - 0.013 * abs(ct))
    lift = np.zeros_like(z)
    tension = np.zeros_like(z)
    for sign, side in [(-1, ".R"), (1, ".L")]:
        clav = local_pose(p, "Sleeve" + side)
        elbow = local_pose(p, "Cuff" + side)
        d = unit(elbow - clav)
        raise_arm = np.clip((d[:, 2] + 1.0) * 0.69, 0, 1)[:, None, None]
        reach = np.clip(-d[:, 1], -0.64, 1)[:, None, None]
        high = clav[:, 2, None, None] - 0.4
        influence = sigmoid((ct * sign - 0.22) / 0.68) * gauss(idx - 5.72, 2.26)
        move = (0.68 * high + 0.041 * raise_arm + 0.009 * reach) * influence
        z += move
        lift += move
        pull = reach * influence
        y += influence * clav[:, 1, None, None] * 0.35 - 0.017 * pull
        x += sign * influence * ((abs(clav[:, 0, None, None]) - 0.185) * 0.55 + 0.004 * raise_arm)
        tension += sigmoid((ct * sign + 0.04) / 0.65) * (0.85 * raise_arm + 0.45 * abs(reach))
    norm = unit(
        np.stack(
            [
                np.broadcast_to(ct, x.shape),
                np.broadcast_to(st * 1.14, x.shape),
                0.46 * gauss(idx - 7.4, 1.14) + np.zeros_like(x),
            ],
            -1,
        )
    )
    body = np.stack([x, y, z], -1)
    # A gravity and acceleration load in moving chart coordinates.
    clearance = (
        field([22, 23, 22, 22, 20, 16, 16, 16, 12, 11])
        if suit
        else field([19, 22, 22, 18, 14, 13, 12, 12, 11, 10])
    )
    if female:
        clearance = field([10, 12, 24, 12, 14, 17, 14, 13, 12, 10])
    if who == "Host":
        clearance += 0.008
    # Wrinkle direction follows the changing tensile diagonal below the arm.
    line = 3.9 - 1.38 * (1 - abs(ct)) + 0.25 * tension
    fold = (0.0035 + 0.011 * tension) * (
        gauss(idx - line, 0.42) - 0.68 * gauss(idx - line + 0.64, 0.44)
    )
    gather = (
        gauss(idx - 2.4, 1.06) * (0.004 + 0.005 * female) * np.cos(12 * a + idx * 0.92 - 0.6 * tension)
    )
    folds = fold + gather + 0.0026 * np.cos(9 * a + idx * 0.36) * gauss(idx - 3.0, 2.4)
    if who == "Bob":
        folds += 0.0042 * gauss(idx - 6.6, 1.6) * np.cos(a * 13)
    if s.get("sewn") and female:
        # Ease gathered into the binding at the neckline and the waistband.
        folds += (
            (0.009 if who == "Bob" else 0.003)
            * np.cos(11 * a + 0.31 * idx)
            * (gauss(idx - 6.35, 1.55) + gauss(idx - 2.86, 0.91))
        )
    if suit:
        # Allowance for canvas and shoulder pad. Roll the front edges
        # away from the shirt and open a shallow vent at the hem.
        folds += 0.009 * gauss(abs(ct) - 0.45, 0.2) * gauss(idx - 4.75, 1.2) * front
        folds += 0.004 * gauss(idx - 6, 1.16) * abs(ct)
    # Keep the lowest rings clear of the thighs in the seated shots.
    if s.name in ("11", "19"):
        w = sigmoid((3.3 - idx) / 2.5)[..., None]
        body = body * (1 - w) + (old - norm * clearance[..., None]) * w
    if s.name == "28d":
        if who in ("Bob", "Pony", "Host"):
            body[:, :3, :, 2] = old[:, :3, :, 2]
            if who == "Pony":
                body[:, :3, :, :2] *= np.array([0.93, 0.96, 1])[None, :, None, None]
        elif suit:
            body[:, :3, :, 1] += 0.66 * (old[:, :3, :, 1] - body[:, :3, :, 1])
            body[:, :2, :, 0] *= 1.14
            body[:, :2, :, 1] *= 1.12
            body[:, :2, :, 2] += 0.011 * front**6
            body[:, :2, :, 2] -= 0.016
    if s.name == "30b":
        body[:, :3] = 0.55 * body[:, :3] + 0.45 * (old[:, :3] - clearance[:, :3, :, None] * norm[:, :3])
    if s.get("silhouette_fit"):
        import proportions

        proportions.trunk(s, who, body, root)
    if s.get("human_capture"):
        import wardrobe

        wardrobe.cut(s, who, body, ct, st, lift)
        # Ease off the upper spine rotation towards the waistband.
        angles = np.asarray(r["lumbar"]).reshape(F, 3)
        influence = np.array([0.68, 0.67, 0.58, 0.39, 0.19, 0.07, 0, 0, 0, 0])[None, :, None, None]
        body -= np.cross(angles[:, None, None], body) * influence
    if s.get("sewn"):
        import fabric

        fabric.profile(s, who, body, ct, st)
    collider = surf("Body / rib cage and pelvis " + who, root, body, skin, hidden=True)
    collider["role"] = "deforming body collider"
    softness = np.clip(0.35 + 0.5 * gauss(idx - 2.25, 1.7), 0, 1)[0]
    lining = pbd(body + 0.42 * norm * clearance[..., None], body, norm, softness, 0.00081)
    outer = pbd(body + norm * (clearance + folds)[..., None], lining, norm, softness, 0.00143)
    if s.get("sewn"):
        fabric.drape(s, who, "body", body, norm, lining, outer, stats)
    # The armhole boundary is shaped into a rounded opening. Stations
    # inside each hole are unused by the stitched render surface.
    for side in [".L", ".R"]:
        wool = next(
            o for o in r.children if name(o) == "Wool" and o.vertex_groups[1].name.endswith(side)
        )
        ids = list(wool["seam_indices"])
        seam = outer.reshape(F, -1, 3)[:, ids]
        for j in range(3):
            seam = 0.66 * seam + 0.17 * (np.roll(seam, 1, 1) + np.roll(seam, -1, 1))
        outer.reshape(F, -1, 3)[:, ids] = seam
    write(shirt, outer.reshape(F, -1, 3))
    layer = next(o for o in root.children if o.get("under") == shirt.name)
    write(layer, lining.reshape(F, -1, 3))
    stats["shoulder_lift_mm"] = round(float(lift.max() * 1000), 2)
    stats["torso_gravity_mm"] = round(
        float(np.max(np.linalg.norm(outer[:, :4] - body[:, :4], axis=-1)) * 1000), 2
    )
    neck(s, root, p, skin, size)
    return outer


def neck(s, root, p, mat, size):
    obj = next(o for o in root.children if name(o) == "Throat bridge")
    old = coords(obj).reshape(-1, 14, 40, 3)
    t = np.linspace(0, 1, 14)[None, :, None]
    a = np.arange(40) * pi / 20
    axis = old.mean(2, keepdims=True)
    axis[:, :, :, 2] -= 0.025 * (1 - t) ** 2
    turn = (np.linalg.inv(p["root"]) @ p["Head"])[:, 0, 1, None, None]
    # Paired sternocleidomastoid ridges rotate toward the mastoid.
    ridge = gauss(abs(np.cos(a) - 0.22 * turn * t) - (0.28 + 0.67 * t), 0.17) * np.maximum(
        -np.sin(a), 0
    )
    rad = np.interp(t, [0, 0.21, 0.46, 0.74, 1], [0.113, 0.076, 0.057, 0.062, 0.072]) * size
    rad = rad + 0.0046 * ridge + 0.003 * gauss(t - 0.52, 0.15) * gauss(np.cos(a), 0.34)
    q = axis + np.stack((rad * np.cos(a), rad * 0.945 * np.sin(a), np.zeros_like(rad)), axis=-1)
    q[..., 2] += 0.012 * t * np.sin(a)
    write(obj, q.reshape(len(q), -1, 3))
    obj.data.materials[0] = mat
