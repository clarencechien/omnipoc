"""Constrained performance layering on the original blocking, in armature metres."""

from pathlib import Path
import numpy as np
from mathutils import Matrix
import palms, perform
from rigging import circle
from source import unit

D = Path(__file__).resolve().parent
CAST = ["Lead", "Junior", "Senior", "Bob", "Pony", "Host"]
TALKS = ["19_08", "18_08", "19_08", "18_08", "19_08", "18_08"]


def filter3(a, n=2):
    for _ in range(n):
        pad = np.pad(a, [(1, 1)] + [(0, 0)] * (a.ndim - 1), mode="edge")
        a = (pad[:-2] + 2 * pad[1:-1] + pad[2:]) * 0.25
    return a


def channels(shot, j, side, F):
    u = np.linspace(0, 1, F)
    mirror = False
    if shot == "30b":
        clip = "02_01"
        # Align the right heel strikes with the existing ice path. Wrap a
        # complete stride, crossfading a few source samples at the seam.
        x = np.arange(F) * 136 / 24.76
        frame = x % 136 + 14
    elif shot == "19" and j < 3:
        clip = "79_85"
        frame = 283 + u * 398 + [-9, 33, 5][j] + 12 * np.sin(u * 5 + j)
    elif (shot == "11" and j == 5) or shot == "19":
        clip = TALKS[j]
        frame = [0, 0, 0, 38, 220, 1295][j] + u * 475
    else:
        clip = ["13_09", "14_37", "23_13", "22_13", "14_37", "23_13"][j]
        mirror = (clip in ["14_37", "22_13"]) != (side == ".L")
        low, top, fall = {
            "13_09": (92, 292, 470),
            "14_37": (40, 208, 405),
            "23_13": (466, 657, 813),
            "22_13": (0, 97, 210),
        }[clip]
        if shot == "28d":
            frame = np.interp(
                u,
                [0, 0.115, 0.39 + 0.013 * (j - 2), 0.84, 1],
                [low, low + 12, top - 18, top + 23, top + 36],
            )
        else:
            frame = np.interp(
                u, [0, 0.126, 0.41, 0.58, 0.88, 1], [low, low + 11, top - 17, top + 13, fall - 14, fall]
            )

    def sample(a, t):
        t = t.clip(0, len(a) - 1.00001)
        ii = t.astype(int)
        return a[ii] + (t - ii)[:, None] * (a[ii + 1] - a[ii])

    p = {}
    with np.load(D / "centres.npz") as db:
        for key in db.files:
            if not key.startswith(clip + "_"):
                continue
            name = key[len(clip) + 1 :]
            a = db[key].astype(float)
            if shot == "30b":
                a -= np.linspace(0, 1, len(a))[:, None] * (a[-1] - a[0])
                h = np.clip((frame - 130) / 20, 0, 1)[:, None]
                v = sample(a, frame) * (1 - h) + h * sample(a, frame - 136)
            else:
                v = sample(a, frame)
            if mirror:
                name = name.replace("Right", "Tmp").replace("Left", "Right").replace("Tmp", "Left")
                v[:, 0] *= -1
            p[name] = filter3(v)
    return p, clip, mirror


def move(m, q):
    m = m.copy()
    m[:, :3, 3] = q
    return m


def apply(m, v):
    return np.einsum("fij,fj->fi", m[:, :3, :3], v)


def bake(r, goals):
    act = r.animation_data.action
    for k, mats in goals.items():
        b = r.pose.bones[k]
        for fc in list(act.fcurves):
            if fc.data_path.startswith(b.path_from_id() + "."):
                act.fcurves.remove(fc)
        loc = []
        rot = []
        for i, m in enumerate(mats):
            kwargs = {}
            if b.parent:
                kwargs = dict(
                    parent_matrix=Matrix(goals[b.parent.name][i]),
                    parent_matrix_local=b.parent.bone.matrix_local,
                )
            mat = b.bone.convert_local_to_pose(Matrix(m), b.bone.matrix_local, invert=True, **kwargs)
            q = mat.to_quaternion()
            if rot and q.dot(rot[-1]) < 0:
                q.negate()
            loc.append(mat.translation)
            rot.append(q)
        b.rotation_mode = "QUATERNION"
        palms.curve(act, b, "location", np.array(loc))
        palms.curve(act, b, "rotation_quaternion", np.array(rot))


def solve(s, r, p):
    who = r.name[4:]
    j = CAST.index(who)
    shot = s.name
    walk = shot == "30b"
    stand = shot == "28d"
    typing = shot == "19" and j < 3
    F = s.frame_end
    u = np.linspace(0, 1, F)
    slot = next((x for x in (".R", ".L") if "handle" + x in p), None)
    moc, clip, mirror = channels(shot, j, slot, F)

    def centered(v):
        return v - v.mean(0)

    def limb(k):
        return centered(moc[k] - moc["Hips"])

    def limit(v, x):
        return x * np.tanh(v / x)

    def beat(center, width):
        return np.exp(-(((u - center) / width) ** 2))

    hip = centered(moc["Hips"])
    tilt = limb("Neck") * 0.68 + limb("Spine1") * 0.32
    shoulder = moc["LeftArm"] - moc["RightArm"]
    hips = moc["LeftUpLeg"] - moc["RightUpLeg"]
    twist = centered(shoulder[:, 1] - 0.31 * hips[:, 1])
    reach = beat(0.39 if stand else 0.50, 0.20)
    yaw = limit(twist * 1.75, 0.16)
    pitch = limit(-tilt[:, 1] * 1.76, 0.105)
    roll = limit(tilt[:, 0] * 1.38, 0.084)
    displacement = limit(hip, np.array([0.036, 0.026, 0.022]))
    if walk:
        displacement *= np.array([0.67, 0.12, 0.56])
    elif stand:
        direction = -1 if slot == ".R" else 1
        anticipation = beat(0.12 + 0.007 * j, 0.072)
        displacement[:, 0] += direction * (0.025 * reach - 0.012 * anticipation)
        displacement[:, 2] -= 0.016 * anticipation
        pitch += 0.038 * reach
        yaw -= direction * 0.057 * reach
    elif shot == "11" and slot:
        displacement *= 0.51
        displacement[:, 1] -= 0.011 * beat(0.42, 0.21)
        pitch += 0.04 * beat(0.395, 0.17)
    elif typing:
        displacement *= 0.61
        pitch += 0.034 * np.sin(5.8 * u + j * 2.2)
    root = p["root"]
    old = root[:, :3, 3]
    if walk:
        displacement -= 0.44 * centered(old)
    R = np.array(
        [
            Matrix.Rotation(float(a), 4, "Z")
            @ Matrix.Rotation(float(b), 4, "X")
            @ Matrix.Rotation(float(c), 4, "Y")
            for a, b, c in zip(yaw, pitch, roll)
        ]
    )
    delta = move(R, old + displacement - apply(R, old))
    g = {"Spine": delta @ p["Spine"]}
    # Head lags the thorax, preserving the staged eyeline and lip sync.
    head = delta @ p["Head"]
    look = limb("Head") - limb("Neck")
    for i in range(F):
        head[i, :3, :3] = (
            np.array(
                Matrix.Rotation(float(-0.49 * yaw[i] + limit(look[i, 0] * 1.65, 0.05)), 3, "Z")
                @ Matrix.Rotation(float(-0.48 * pitch[i] + limit(-look[i, 1] * 2, 0.07)), 3, "X")
            )
            @ head[i, :3, :3]
        )
    head[:, :3, 3] -= g["Spine"][:, :3, 1] * (0.013 if who in ("Lead", "Junior", "Senior") else 0.008)
    g["Head"] = head
    report = {
        "clip": clip,
        "mirror": bool(mirror),
        "hip_shift_mm": np.round(np.ptp(displacement, axis=0) * 1000, 2).tolist(),
        "chest_turn_deg": round(float(np.rad2deg(np.ptp(yaw))), 2),
    }
    # Lumbar fabric offsets ease the hip/chest transition across jacket rings.
    r["lumbar"] = np.stack([pitch, roll, yaw], 1).ravel().tolist()
    for side, sig, src in [(".R", -1, "Right"), (".L", 1, "Left")]:

        def xyz(key):
            return p[key + side][:, :3, 3]

        grip = side == slot
        hand = p["Hand" + side].copy()
        arm = limb(src + "Arm")
        elbow = limb(src + "ForeArm")
        wrist = limb(src + "Hand")
        a = (delta @ p["ClavicleTip" + side])[:, :3, 3] + limit((arm - tilt) * 0.57, 0.023)
        b = xyz("Elbow") + displacement + limit(elbow * 0.5, 0.067)
        c = xyz("Hand").copy()
        loose = (stand and not grip) or walk
        if loose:
            # Transport an open hand in a dorsal-out frame along the
            # forearm. The captured elbow provides the bend plane.
            c = (
                old
                + displacement
                + np.array([sig * 0.267, -0.081, -0.12])
                + limit(wrist * 0.8, np.array([0.045, 0.18, 0.045]))
            )
            if walk:
                c[:, 1] = -0.072 + wrist[:, 1] * 0.92
                c[:, 2] += 0.035
            else:
                c[:, 1] += 0.049 * reach
                c[:, 0] += sig * (0.014 + 0.052 * reach)
            b = old + displacement + np.array([sig * 0.265, 0.048, 0.128]) + limit(elbow * 0.8, 0.11)
            if stand:
                # Give the empty arms distinct business. The host and
                # senior draw a hand towards their apron or jacket, the
                # junior opens his elbow, the others counterbalance.
                inward, forward, high = [
                    (0.008, 0.038, 0.007),
                    (0.021, 0.086, 0.038),
                    (0.133, 0.148, 0.217),
                    (0.039, 0.111, 0.069),
                    (0.018, 0.065, 0.029),
                    (0.16, 0.17, 0.259),
                ][j]
                w = 0.76 + 0.24 * beat(0.51 + 0.034 * j, 0.29)
                c += w[:, None] * np.array([-sig * inward, -forward, high])
                b[:, 0] += sig * (0.017 + 0.037 * high)
                b[:, 1] += 0.016 * reach
                if j in (2, 5):
                    b[:, 1] -= 0.067
                    b[:, 2] -= 0.022
        elif typing:
            c += limit(wrist * 0.57, np.array([0.0031, 0.009, 0.0025]))
        elif grip:
            # Keep the original mug centre during the clink.
            lock = 1 - np.clip((0.152 - np.abs(u - 0.5)) / 0.088, 0, 1) if shot == "11" else np.ones(F)
            c += lock[:, None] * (
                limit(wrist * 0.225, np.array([0.025, 0.027, 0.043])) + displacement * 0.4
            )
            b = xyz("Elbow") + limit(elbow * 0.27, 0.039) + displacement * 0.52
        else:
            c += limit(wrist * 0.36, np.array([0.036, 0.039, 0.034])) + displacement * 0.62
        # Allow clavicular reach before clamping a free wrist. Moving the
        # proximal anchor keeps staged points of prop contact in world space.
        d = unit(c - a)
        stretch = np.maximum(0, np.linalg.norm(c - a, axis=1, keepdims=True) - 0.581)
        if loose:
            c -= stretch * d
        else:
            a += stretch * d
        mid = circle(np.stack([a, b, c], axis=1), 0.305, 0.282, sig, None)
        g["ClavicleTip" + side] = move(p["ClavicleTip" + side], a)
        g["Elbow" + side] = move(p["Elbow" + side], mid)
        g["Hand" + side] = move(hand, c)
        palm = p["Palm" + side].copy()
        if loose:
            y = unit(c - mid)
            x = unit(np.cross(y, np.array([sig, -0.29, 0])))
            if stand:
                # Pronate the forearm gradually. Keep a small wrist
                # extension so the hand does not continue the sleeve axis.
                angle = [0.33, 0.51, 0.75, 0.43, 0.24, 0.65][j] * (-sig) + 0.095 * np.sin(
                    6 * u[:, None] + j
                )
                x = x * np.cos(angle) + np.cross(y, x) * np.sin(angle)
                y = unit(y + 0.085 * np.cross(x, y))
            palm[:, :3, :3] = np.stack([x, y, np.cross(x, y)], axis=-1)
        else:
            curl = limit(wrist[:, 1] * 0.49, 0.091)
            if not grip:
                for i, v in enumerate(curl):
                    palm[i, :3, :3] = np.array(Matrix.Rotation(float(v), 3, "X")) @ palm[i, :3, :3]
        g["Palm" + side] = move(palm, c)
        report[side] = {
            "wrist_change_mm": round(1000 * float(np.max(np.linalg.norm(c - xyz("Hand"), axis=1))), 2),
            "length_error_mm": round(
                1000
                * float(
                    max(
                        abs(np.linalg.norm(a - mid, axis=1) - 0.305).max(),
                        abs(np.linalg.norm(mid - c, axis=1) - 0.282).max(),
                    )
                ),
                4,
            ),
        }
        if stand or walk:
            hip_position = (delta @ p["Thigh" + side])[:, :3, 3]
            knee = xyz("Knee") + 0.49 * (hip_position - xyz("Thigh"))
            g["Knee" + side] = move(p["Knee" + side], knee)
    print("CAPTURE", who, report, flush=True)
    return g, report


def layer(s, rigs):
    s["palm_dorsal_out"] = s.name in ("28d", "30b")
    original = perform.capture(s, rigs)
    info = {}
    for r in rigs:
        goals, info[r.name[4:]] = solve(s, r, original[r])
        bake(r, goals)
    s.frame_set(1)
    return info
