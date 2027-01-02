"""Lead turns away from the board and punches the air on his right.

Author the return of the free left hand in the rib cage before solving
the clavicles and dressing the sleeves. Do not retime the two pairs.
"""

from contextlib import contextmanager
from unittest.mock import patch
import numpy as np
from joints import angle, aim, around, length, mul, partial, smooth, unit, vec
from sweep_gesture import coordinates

START = 70
FINISH = 120
N = 124
REVISION = "curl into the turn v2"


def profile():
    return dict(
        performance=REVISION,
        shot="20",
        actor="Lead",
        side=".L",
        hold_through=START,
        restored_by=FINISH,
    )


def gather(t):
    if t.shot != "20" or t.who != "Lead":
        return
    if ".L" in t.props or t.F != N or hasattr(t, "rally"):
        raise ValueError("Check the free hand on the board turn")
    sh, el, w, tip = [t.at(p + ".L") for p in ("Arm", "Forearm", "Wrist", "Finger.2.1")]
    f = np.arange(1, t.F + 1)
    # Release only after the hand has left the notice. Include the two
    # reversals in the wind-up, then the smaller response at the chest.
    wind = smooth((f - START) / 8.5) * smooth((FINISH - f) / 11)
    q = smooth((f - 76) / 11)
    bend = smooth((f - 75) / 7) * smooth((91 - f) / 7)
    pump = smooth((f - 88) / 10) * smooth((111 - f) / 9)
    lag = smooth((f - 90) / 10) * smooth((114 - f) / 10)
    chest = t.R["Chest"]
    high = vec(
        0.087 - 0.033 * q + 0.034 * pump,
        0.041 - 0.138 * q - 0.065 * pump,
        -0.204 + 0.023 * q + 0.010 * pump,
    )
    low = vec(
        -0.113 - 0.012 * q + 0.068 * lag,
        -0.227 + 0.057 * q + 0.048 * lag + 0.022 * bend,
        0.037 + 0.104 * q + 0.047 * lag + 0.05 * bend,
    )

    def travel(bone, v, direction):
        goal = mul(chest, unit(direction))
        turn = aim(v, unit(v) * (1.0 - wind[:, None]) + goal * wind[:, None])
        turn[wind == 0] = np.eye(3)
        t.place(bone, turn @ t.R[bone])
        return turn

    travel("Arm.L", el - sh, high)
    turn = travel("Forearm.L", w - el, low)
    for k in t.parents:
        if k.endswith(".L") and k.startswith(("Twist", "Wrist", "Finger")):
            t.place(k, turn @ t.R[k])
    moved = t.at("Wrist.L")
    new_tip = t.at("Finger.2.1.L")
    flex = angle(w - el, tip - w)
    updated = angle(moved - t.at("Forearm.L"), new_tip - moved)
    if np.max(abs(updated - flex)) > 1.0e-5 or np.max(length((new_tip - tip)[wind == 0])) > 1.0e-6:
        raise ValueError("The hand must travel with the forearm")
    t.rally = profile()


# Long axes of the three phalanges, measured from the forward direction
# of the palm, then abduction. These are absolute directions. 248 is
# not the amount of flexion at a single joint.
SHAPE = (
    ((64, 44, -27), (26, -11, -56)),
    ((53, 129, 199), (4, -1, -7)),
    ((63, 153, 238), (3, -2, -8)),
    ((66, 153, 226), (6, 0, -5)),
    ((79, 164, 248), (4, -3, -9)),
)


def knuckles(t):
    """Fold the little finger first. Bring the thumb around the outside.

    Delay the response at chest height by just over two frames. Leave the
    mocap alone during the peel, and release into it again after the beat.
    """
    if t.shot != "20" or t.who != "Lead":
        return
    if t.props:
        raise ValueError("Two free hands required")
    for tag in (".R", ".L"):
        row, palm, front = coordinates(t, tag)
        f = np.arange(1, t.F + 1) - (2.25 if tag == ".L" else 0.0)
        for d, (curl, fan) in enumerate(SHAPE, 1):
            for j, (bend, lean) in enumerate(zip(curl, fan), 1):
                key = f"Finger.{d}.{j}" + tag
                phase = (2.25 if d == 1 else -0.52 * (d - 2)) + 0.26 * (j - 1)
                cue = smooth((f - 81 - phase) / 12) * smooth((115 + min(phase, -0.35) - f) / 11)
                squeeze = np.exp(-(((f - 98.5 - phase * 0.8) / 3.8) ** 2))
                cue *= 0.937 + 0.063 * squeeze
                a, b = np.radians([bend, lean])
                axis = np.cos(b) * (np.cos(a) * front + np.sin(a) * palm) + np.sin(b) * row
                turn = partial(aim(t.at(key, 1) - t.at(key), axis), cue)
                turn[cue == 0] = np.eye(3)
                if d == 1:
                    # Clear the index on both the inward and outward paths.
                    avoid = smooth((f - 78) / 5) * smooth((94 - f) / 5) + 0.68 * smooth(
                        (f - 104) / 6
                    ) * smooth((117.5 - f) / 5)
                    extra = avoid * np.radians((6.0, 12.0, 19.0)[j - 1])
                    turn = around(row, (-1 if tag == ".L" else 1) * extra) @ turn
                t.place(key, turn @ t.R[key])


def roll(tag, frames):
    """Axial turn toward the spectator in degrees. Fade before resuming the take."""
    if tag not in (".L", ".R"):
        raise ValueError(tag)
    n = frames if tag == ".R" else frames - 1.85
    lift = smooth((n - 79) / 16) * smooth((118 - n) / 13)
    press = smooth((n - 91) / 9) * smooth((112 - n) / 10)
    return (40 * lift + 12 * press) if tag == ".R" else (-35 * lift - 12 * press)


def salute(t):
    """Share pronation with the twist bone while retaining the wrist path.
    Move the closed fingers as a unit. Keep the thumb clear of the index.
    """
    if t.shot != "20" or t.who != "Lead":
        return
    for tag in (".R", ".L"):
        amount = np.radians(roll(tag, np.arange(1, t.F + 1)))
        key = "Wrist" + tag
        low = t.at(key) - t.at("Forearm" + tag)
        axis = t.at(key, 1) - t.at(key)
        hand = around(axis, amount)
        for bone, mix in (("Forearm", 0.19), ("Twist", 0.71)):
            t.place(bone + tag, around(low, mix * amount) @ t.R[bone + tag])
        t.place(key, hand @ t.R[key])
        for k in t.parents:
            if k.startswith("Finger.") and k.endswith(tag):
                t.place(k, hand @ t.R[k])
    t.celebration_roll = REVISION


GUEST_FOLDS = {".R": 4, ".L": 6}


def inner_elbows(a):
    """Protect both elbows during Junior's recoil after the double high five."""
    if a.shot != "20" or a.who != "Junior":
        return
    from sweep_platter import fold_mask
    from sweep_sleeve import soften_elbow

    a.cheer_folds = {}
    for side, passes in GUEST_FOLDS.items():
        key = "Arm" + side
        arm = a.surfaces[key]
        q = np.asarray([v.co[:] for v in arm.data.vertices]) - a.take.rest[key][1]
        weight = fold_mask(q, a.who, side) if side == ".R" else inner_left(q)
        a.cheer_folds[side] = soften_elbow(arm, weight, passes, "Cheer", side)


def inner_left(q):
    toward = -0.91 * q[:, 0] - 0.41 * q[:, 1]
    return smooth((0.082 - np.abs(q[:, 2] + 0.003)) / 0.061) * smooth((toward + 0.014) / 0.034)


def guest(a):
    if (
        a.who != "Junior"
        or a.shot != "20"
        or getattr(a, "cheer_folds", None) != GUEST_FOLDS
        or not getattr(a, "cheer_shell", False)
    ):
        raise ValueError("Check the retreat from the second palm contact")
    return a.cheer_folds.copy()


def ease(a):
    if a.who != "Lead" or a.shot != "20":
        return
    from sweep_sleeve import soften_elbow

    arm = a.surfaces["Arm.L"]
    base = np.asarray([u.co[:] for u in arm.data.vertices]) - a.take.rest["Arm.L"][1]
    # Only the inside of the left elbow. The crease migrates from the
    # inside edge to the front as the character turns toward the camera.
    zone = 0.44 * base[:, 0] - 0.895 * base[:, 1]
    weight = smooth((0.098 - abs(base[:, 2] - 0.009)) / 0.056) * smooth((zone + 0.022) / 0.033)
    a.rally_fold = soften_elbow(arm, weight, 6, "Turn", ".L")


@contextmanager
def posing():
    import sweep_motion as motion

    import sweep_sleeve as sleeve

    previous = motion.pump
    flex = sleeve.flexion

    def pump(t):
        previous(t)
        gather(t)
        knuckles(t)
        salute(t)

    def bend(a):
        flex(a)
        ease(a)
        inner_elbows(a)

    with patch.object(motion, "pump", pump), patch.object(sleeve, "flexion", bend):
        yield


def confirm(actors):
    take = actors["Lead"].take
    if getattr(take, "rally", None) != profile() or take.shot != "20" or take.who != "Lead":
        raise ValueError("Check the wrist before the high fives")
    if getattr(take, "celebration_roll", None) != REVISION:
        raise ValueError("Check the forearm rotation")
    if getattr(actors["Lead"], "rally_fold", None) != 6:
        raise ValueError("Check the elbow fit")
    return profile()


def require(configs):
    if not configs or any(row.get("rally") != profile() for row in configs):
        raise ValueError("Use the cheer with both arms clear of the ponytail")
