"""Shot-specific constraints on the measured cast skeleton. Locals in metres."""

import sys, json
from pathlib import Path
from math import pi
import numpy as np
from bones import CHART, bones, side
from handpose import Hand, handle_size, STEIN_RADIUS
from joints import (
    T,
    mul,
    dot,
    vec,
    point,
    unit,
    length,
    frame,
    aim,
    partial,
    around,
    rigid,
    angle,
    twist,
    lowpass,
    triangle,
    rotvec,
    bell,
    smooth,
    ease,
    xr,
    yr,
    zr,
)

A = Path(__file__).resolve().parents[1]
sys.path.append(str(A))
from voice import articulation, BOUNDS, SCORE

CAST = ["Lead", "Junior", "Senior", "Bob", "Pony", "Host"]


def close_lips(shot, beat, t, raw, vocal):
    """Keep bilabials on the 25 Hz cut with a bounded jaw excursion.

    A single isolated zero on the capture clock can vanish if a film tick
    falls between two keys. Anchor both sides of the intended film tick.
    Enforce the speed in both directions so an upcoming stop anticipates
    through the preceding vowel. Do not delay the attack of the next one.
    """
    curve = lowpass(np.clip(raw, 0.0, 1.0))
    events = {}
    for onset, consonant, pose in SCORE[shot]:
        if pose != "P":
            continue
        tick = round((onset + beat + 0.01) * 25.0)
        time = tick / 25.0
        if time > t[-1] or np.interp(time, t, vocal) < 0.5:
            continue
        right = np.searchsorted(t, time, side="left")
        left = max(0, np.searchsorted(t, time, side="right") - 1)
        curve[left : right + 1] = 0.0
        events[tick] = consonant
    for path, dt in ((curve, np.diff(t)), (curve[::-1], np.diff(t)[::-1])):
        for i, step in enumerate(dt, 1):
            path[i] = min(path[i], path[i - 1] + 9.65 * step)
    return curve, events


class Take:
    def __init__(self, work, shot, who, fit_keys=True, key_sheet=None):
        self.fit_keys = fit_keys
        self.key_sheet = key_sheet
        with np.load(Path(work) / (shot + "-" + who + ".npz")) as data:
            self.data = d = {k: data[k].astype(float) for k in data}
        self.shot = shot
        self.who = who
        self.index = CAST.index(who)
        self.c = c = CHART[who]
        self.F = n = len(d["root"])
        self.R = {}
        self.D = {}
        self.rest = {}
        self.parents = {}
        self.hands = {}
        self.props = {}
        self.ankles = {}
        self.footrest = 0.0
        self.stats = {}
        self.tips = {}
        self.holds = {}

        def add(name, p, q, parent=None):
            self.rest[name] = (np.array([p, q]) - c.ground) * c.unit * [1, -1, -1]
            self.parents[name] = parent

        bones(who, add)
        m = d["world"]
        self.world = rigid(frame(m[:, :3, 1], m[:, :3, 2]), m[:, :3, 3])
        if shot == "11" and who in ("Pony", "Bob"):
            self.world[:, 0, 3] *= 0.898
            self.world[:, 1, 3] *= 0.953
        if shot == "11":
            if who in ("Junior", "Senior"):
                self.world[:, 0, 3] *= 1.108
                self.world[:, 1, 3] -= 0.052
            if who == "Lead":
                self.world[:, 1, 3] += 0.117
        elif shot == "28d":
            self.world[:, 0, 3] = [-0.281, -0.918, 0.461, -1.549, 1.098, 1.746][self.index]
        self.output = BOUNDS[shot][1] - BOUNDS[shot][0]
        self.t = np.arange(n) * self.output / (25.0 * n)
        self.u = np.linspace(0, 1, n)
        self.seated = shot in ("11", "19") and who != "Host"
        self.walk = shot == "30b"
        self.toast = shot == "28d"
        self.desk = shot == "19"
        self.phase = phase = self.index * 1.821 + 2.62 * self.t
        self.lift = (
            ease(0.118, 0.394, self.u) * ease(0.934, 0.562, self.u)
            if shot == "11"
            else ease(0.081 + 0.019 * self.index, 0.359 + 0.018 * self.index, self.u)
        )
        self.base = np.broadcast_to(np.eye(3), (n, 3, 3))
        self.body()
        for s in (-1, 1):
            self.leg(s)
        for s in (-1, 1):
            self.arm(s)
        self.expression()
        self.check()

    def move(self, k):
        return self.data[k][:, :3, 3]

    def place(self, k, R, head=None):
        R = np.broadcast_to(R, self.base.shape)
        if head is None:
            head = self.joint(k)
        self.D[k] = rigid(R, head - mul(R, self.rest[k][0]))
        self.R[k] = R

    def joint(self, k):
        return point(self.D[self.parents[k]], self.rest[k][0])

    def at(self, k, j=0):
        return point(self.D[k], self.rest[k][j])

    def bone(self, k):
        return self.rest[k][1] - self.rest[k][0]

    def L(self, k):
        return length(self.bone(k))

    def tolocal(self, p):
        return mul(T(self.world[:, :3, :3]), p - self.world[:, :3, 3])

    def body(self):
        i = self.index
        R = lowpass(rotvec(self.data["root"][:, :3, :3]), 1)
        W = lowpass(self.move("root"), 1)
        p = W.copy()
        # Solve the foot contacts first and lower the pelvis by just enough
        # to keep both femurs and tibias at their measured rest lengths.
        height = self.rest["Pelvis"][0, 2]
        if self.walk:
            p[:, 2] = height + (p[:, 2] - 0.917) * 0.646 - 0.006
            p[:, 0] *= 0.93
        elif self.seated:
            p[:, 2] = 0.55 + np.clip(p[:, 2] - 0.55, -0.012, 0.016)
            if self.desk:
                # Accommodate a deeper rib cage at the same key travel.
                p[:, 1] += 0.094 if i == 2 else -0.019
            else:
                p[:, 1] -= 0.026 * self.lift
        else:
            p[:, 2] = height - 0.014 + 0.543 * (W[:, 2] - np.mean(W[:, 2]))
            p[:, 1] *= 0.75
            p[:, 0] *= 0.87
            if self.toast:
                # Each actor settles on the foot that will carry the toast.
                # The knees flex just before the arm arrives, then rebound
                # softly as the glass comes to rest.
                timing = [0.341, 0.402, 0.433, 0.362, 0.471, 0.506][i]
                transfer = ease(0.038 + 0.022 * i, timing, self.u)
                compress = bell(self.u - timing + 0.092, 0.079)
                hold = bell(self.u - timing - 0.097, 0.196)
                recover = bell(self.u - 0.819 - 0.014 * i, 0.143)
                lead = [-1.0, -1.0, 1.0, -1.0, 1.0, 1.0][i]
                p[:, 0] += lead * (0.027 * transfer - 0.01 - 0.014 * recover)
                p[:, 1] -= (0.009 + 0.013 * hold) * transfer
                p[:, 2] += 0.0118 * hold - 0.0173 * compress - 0.0096 * recover
        hip = zr(R[:, 2] * 0.689) @ yr(R[:, 1] * (0.38 if not self.walk else 0.57)) @ xr(R[:, 0] * 0.39)
        lower = p[:, 2].copy()
        for s in [-1, 1]:
            tag = side(s)
            foot = self.move("Foot" + tag)
            pitch = np.zeros(self.F)
            if self.walk:
                old = self.data["Foot" + tag]
                pitch = np.arctan2(-old[:, 2, 2], old[:, 2, 1]) * 0.787
                up = np.maximum(foot[:, 2] - 0.0901, 0.0)
                height0 = self.rest["Foot" + tag][0, 2]
                up = np.maximum(up * 0.731, np.sin(pitch) * 0.211 - (1 - np.cos(pitch)) * height0)
                up = np.maximum(up, -np.sin(pitch) * 0.074 - (1 - np.cos(pitch)) * height0)
                yaw = s * 0.031
                dest = vec(0.817 * foot[:, 0], foot[:, 1], height0 + up)
            elif self.seated:
                yaw = s * (0.086 if i in (3, 4) else 0.175)
                dest = vec(
                    s * (0.108 if i in (3, 4) else 0.143),
                    foot[:, 1] + 0.058 * s + 0.022 * i / 5,
                    self.rest["Foot" + tag][0, 2],
                )
                if self.who == "Senior":
                    # His shin is short relative to a standard seat. Give
                    # both soles a solid tread instead of letting the two-bone
                    # reach limit pull one heel off the ground.
                    self.footrest = 0.087 if self.desk else 0.073
                    dest[:, 0] = s * 0.152
                    dest[:, 1] = (-0.308 if self.desk else -0.355) + s * 0.018
                    dest[:, 2] += self.footrest
            else:
                yaw = s * (0.057 if i in (3, 4) else 0.105)
                base = self.rest["Foot" + tag][0]
                dest = vec(
                    base[0] + s * (0.026 if i in (3, 4) else 0.021) + self.t * 0,
                    base[1] + s * (0.023 + 0.007 * np.sin(i)),
                    base[2],
                )
                if self.toast:
                    yaw += (
                        s * [0.048, 0.114, 0.087, 0.119, 0.043, 0.135][i]
                        + [0.067, -0.076, 0.056, -0.041, 0.058, 0.029][i]
                    )
                    dest[:, 0] += s * [0.011, 0.031, 0.039, 0.016, 0.024, 0.041][i]
                    dest[:, 1] = base[1] + s * [0.043, 0.047, -0.028, 0.067, -0.038, -0.052][i]
                    if i == 3:
                        dest[:, 0] -= s * 0.018
            self.ankles[tag] = (dest, zr(yaw) @ xr(pitch))
            top = p + mul(hip, self.rest["Thigh" + tag][0] - self.rest["Pelvis"][0])
            r = self.L("Thigh" + tag) + self.L("Shin" + tag)
            dy = length((dest - top)[:, :2])
            mx = np.sqrt(np.maximum(0, (r - 0.009) ** 2 - dy**2))
            lower = np.minimum(lower, mx + dest[:, 2] - (top[:, 2] - p[:, 2]))
        if not self.seated:
            p[:, 2] = np.minimum(lower, lowpass(lower, 3))
        self.place("Pelvis", hip, p)
        # Distributed rotation, preserving the capture's counter-turn
        # across the lumbar spine. A small clavicle lift is applied below.
        A = (
            R[:, 0]
            + (0.082 if self.desk else 0.025)
            + ((-0.171 if not i else 0.073) * self.lift if self.shot == "11" and self.seated else 0.0)
        )
        B = R[:, 1] * 0.926
        C = R[:, 2] * 1.073
        rhythm = np.sin(self.phase)
        twist0 = 0.0
        if self.toast:
            # The group breaks out of a listening posture at different
            # points in the lyric. Weight rolls onto the leading foot.
            join = ease(0.013 + i * 0.025, 0.393 + 0.017 * i, self.u)
            arc = bell(self.u - 0.351 - 0.043 * i, 0.151) + 0.78 * bell(
                self.u - 0.879 - 0.013 * i, 0.117
            )
            A = A - 0.048 * (join - 0.52 * arc)
            B = B + [-0.043, 0.039, -0.051, 0.087, -0.059, -0.053][i] * arc
            twist0 = (1 if i in (0, 1, 3) else -1) * 0.086 * (1.0 - join) + [
                0.034,
                -0.039,
                0.082,
                -0.076,
                0.083,
                -0.071,
            ][i] * arc
        if self.walk:
            twist0 = -0.079
        self.place("Lumbar", zr(C * 0.921) @ yr(B * 0.876) @ xr(A * 0.878))
        upper = (
            zr(C + twist0) @ yr(B + 0.013 * rhythm) @ xr(A * 1.12 + 0.019 * np.sin(self.phase + 0.73))
        )
        self.place("Chest", upper)
        # The cranial target comes from the source head orientation and its
        # secondary motion. The neck can lead the torso into a new look.
        H = lowpass(rotvec(self.data["pivot"][:, :3, :3]), 1)
        nod = 0.0
        roll = 0.019 * np.cos(self.phase)
        yaw = 0.0
        if self.seated and not self.desk:
            nod = -0.051 + 0.047 * self.lift - 0.063 * bell(self.u - 0.621, 0.057)
            yaw = [0, 0.135, -0.131, 0.132, -0.185, 0][i] * (1 - 0.76 * self.lift)
            if i in (3, 4):
                back = ease(0.531, 0.679, self.u)
                nod -= 0.121 * back
                roll += (0.063 if i == 3 else -0.053) * back
        elif self.desk:
            raise_head = ease(0.189, 0.362, self.u) * ease(0.968, 0.767, self.u)
            if i == 0:
                nod = -0.123 * raise_head + 0.017
                yaw = -0.194 * raise_head
                roll -= 0.089 * raise_head
            elif i in [3, 4]:
                nod = 0.024 - 0.022 * raise_head
                yaw = (0.172 if i == 3 else -0.178) * raise_head
                if i == 3:
                    turn = ease(0.711, 1.415, self.t) * ease(2.97, 2.32, self.t)
                    yaw += 0.181 * turn
                    roll -= 0.078 * turn
                    nod -= 0.055 * turn
                else:
                    # Lead the wave with a tilt, then throw the head back
                    # slightly on the open vowel. Keep a quiet interval
                    # before the eyes return to the keyboard.
                    spring = bell(self.t - 2.832, 0.273)
                    roll += 0.119 * bell(self.t - 2.583, 0.513) + 0.073 * spring
                    nod -= 0.103 * spring
                    yaw += 0.087 * bell(self.t - 2.774, 0.361)
        elif self.toast:
            arc = bell(self.u - 0.415 - 0.012 * i, 0.139)
            nod = -0.018 + 0.064 * arc - 0.047 * bell(self.u - 0.693 - 0.011 * i, 0.071)
            roll += (-0.052 if i in [1, 2, 3] else 0.066) * arc
            yaw = [-0.025, 0.25, -0.22, 0.193, -0.174, -0.19][i] * (1.0 - ease(0.11, 0.383, self.u))
            # Let the turn travel up through the neck before the face
            # catches up. Each performer leads a different reaction.
            beat = bell(
                self.t - [3.44, 2.02, 3.719, 2.249, 2.98, 3.337][i],
                [0.418, 0.379, 0.422, 0.443, 0.373, 0.426][i],
            )
            release = bell(self.t - [3.864, 2.342, 4.017, 2.662, 3.389, 3.858][i], 0.287)
            roll += [0.061, 0.124, -0.098, -0.074, -0.192, 0.088][i] * beat
            nod += [-0.032, -0.061, -0.084, -0.108, -0.153, -0.092][i] * (beat - 0.467 * release)
            yaw += [-0.038, -0.122, 0.131, 0.091, 0.223, -0.148][i] * (beat - 0.22 * release)
            if i == 4:
                roll -= 0.086 * bell(self.t - 4.765, 0.433)
                nod -= 0.062 * bell(self.t - 4.263, 0.353)
            if i == 3:
                roll += 0.052 * bell(self.t - 5.178, 0.361)
                nod -= 0.041 * bell(self.t - 5.321, 0.327)
        elif self.walk:
            nod = -0.039 - 0.088 * bell(self.u - 0.55, 0.157)
            yaw = -0.083 - 0.168 * bell(self.u - 0.458, 0.194)
        head = zr(H[:, 2] + yaw) @ yr(H[:, 1] * 0.91 + roll) @ xr(H[:, 0] + nod)
        self.place("Neck", partial(head @ T(upper), 0.58) @ upper)
        self.place("Skull", head)

    def leg(self, s):
        tag = side(s)
        a = "Thigh" + tag
        b = "Shin" + tag
        p = self.joint(a)
        q, F = self.ankles[tag]
        old = self.move("Knee" + tag) - self.move("Thigh" + tag)
        pole = unit(old) * 0.39 + np.array(
            [s * (0.224 if self.seated else 0.103), -1.0, -0.35 if self.seated else 0.0]
        )
        m, d = triangle(p, q, self.L(a), self.L(b), pole)
        self.place(a, aim(self.bone(a), m - p))
        self.place(b, aim(self.bone(b), d - m))
        self.place("Foot" + tag, F)
        self.stats["foot" + tag + "_error_mm"] = round(float(length(d - q).max() * 1000), 4)

    def lift_mug(self, s, h):
        i = self.index
        tag = h.tag
        t = self.t
        root = self.move("Hand" + tag)
        origin = self.data["handle" + tag]
        swing = np.arctan2(origin[:, 1, 0], origin[:, 0, 0])
        k = h.unit
        # Fingers close around the handle, never the centre of the drink.
        gain = self.lift
        if self.toast:
            lean = bell(self.u - 0.443 - 0.013 * i, 0.135)
            R = (
                zr(0.203 * swing + s * 0.011)
                @ xr(-0.009 - 0.114 * gain - 0.029 * lean + 0.013 * np.sin(self.phase))
                @ yr(-s * (0.078 * lean + 0.036))
            )
            q = root.copy()
            q[:, 0] = s * (0.194 + 0.045 * gain) + 0.292 * (root[:, 0] - 0.149 * s)
            q[:, 1] = (
                0.753 * root[:, 1] - 0.024 - (0.051 if i in (3, 4) else 0.087) * gain - 0.025 * lean
            )
            if i in (2, 5):
                q[:, 0] += s * 0.074 * (1.0 - gain)
                q[:, 1] -= 0.087 * (1.0 - gain)
            q[:, 2] = self.at("Skull", 1)[:, 2] - 0.141 + 0.752 * (root[:, 2] - 1.565) + 0.023 * lean
            q[:, 2] += np.array([0.032, -0.012, 0.018, 0.091, 0.054, 0.035])[i] * gain
            self.holds[tag] = R @ zr(s * (0.506 + 0.45 * gain))
            # Leave enough space on the inside edge of each two-shot
            # for a face and on the outside for the rolled glass rim.
            q[:, 0] += s * (0.023 + (0.017 + [-0.037, 0.019, -0.076, -0.019, -0.007, -0.058][i]) * gain)
            return q, R
        stage = ease(0.098, 0.443, self.u) * ease(0.926, 0.621, self.u)
        # Aim the five rims into a fan over the table. More reach comes
        # from leaning forward, not from extending the wrist bone.
        R = (
            zr((0.314 * swing + s * 0.033) * stage - 0.355 * s * (1 - stage))
            @ yr(0.041 * s * np.cos(self.phase))
            @ xr(0.029 * np.sin(self.phase) - 0.091)
        )
        # The grip spins about the cylindrical post without letting go.
        # Direct each cup radially so neighbours never reach through one
        # another or through the lead's drink at the centre of the toast.
        twist = s * (
            (1 - stage) * 0.691 + stage * np.array([1.179, 1.237, 1.173, 1.431, 1.434, 1.0])[i]
        )
        # The glass axes converge towards each other when the rims meet.
        # Rotate the hand with its handle to preserve the cylindrical grip.
        theta = [0, -1.25663706, 1.25663706, -2.51327412, 2.51327412, 0][i]
        tip = unit(
            mul(
                T(self.world[:, :3, :3]),
                np.array([-0.066 * np.sin(theta), -0.066 * np.cos(theta), 1.0]),
            )
        )
        R = aim(R[:, :, 2], unit(R[:, :, 2] * (1 - stage[:, None]) + tip * stage[:, None])) @ R
        mug = R @ zr(twist)
        self.holds[tag] = mug
        R = R @ zr(
            0.446 * stage + 0.129 * (1 - stage)
            if not i
            else (s * 0.296 * stage if i in (1, 2) else -s * 0.162 * stage)
        )
        q = root.copy()
        q[:, 0] = 0.534 * q[:, 0] + s * 0.124
        q[:, 1] = 0.675 * q[:, 1] - 0.091
        q[:, 2] = 0.855 + 0.89 * (q[:, 2] - 0.81) + 0.041 * stage
        if i == 2:
            # Make room for the double facing at the start of the lift.
            # Keep a continuous arc into the common rendezvous.
            release = ease(0.252, 0.055, self.u)
            q[:, 0] -= 0.022 * release
            q[:, 1] -= 0.036 * release
            q[:, 2] += 0.011 * release
        radius = 0.11456 - 0.013014 * bell(self.u - 0.518, 0.056)
        height = 0.996 + 0.012 * (1 - 0.91 * stage) * np.sin(self.phase)
        height -= (max(89.0, handle_size(self.who)[1] + 21.2) - 89.0) * 0.001 * stage
        center = self.tolocal(vec(np.sin(theta) * radius, np.cos(theta) * radius, height))
        reach = (
            center
            + mul(R, h.off)
            + mul(mug, np.array([s * ((STEIN_RADIUS + handle_size(self.who)[2]) * 0.001), 0.0, 0.0]))
        )
        return q + (reach - q) * stage[:, None], R

    def invitation(self, wrist, s):
        """Secondary-hand action for the ensemble. Measured from the moving thorax."""
        i = self.index
        t = self.t
        call = (
            bell(t - 1.692 - 0.216 * i, 0.428)
            + 0.734 * bell(t - 3.844 - 0.081 * i, 0.489)
            + 0.516 * bell(t - 5.031 - 0.062 * i, 0.289)
        )
        wait = [0.596, 1.042, 1.672, 0.601, 1.129, 0.854][i]
        rise = ease(wait, wait + [0.973, 1.152, 0.639, 0.968, 1.245, 0.826][i], t)
        gain = rise * (1.0 - [0.65, 0.51, 0.16, 0.458, 0.682, 0.372][i] * ease(4.975, 5.95, t))
        p = self.at("Chest")
        rest = wrist.copy()
        rest[:, 0] = (
            p[:, 0]
            + s * [0.184, 0.212, 0.341, 0.189, 0.201, 0.334][i]
            + 0.256 * (wrist[:, 0] - wrist[:, 0].mean())
        )
        rest[:, 1] = p[:, 1] - 0.1 + 0.25 * (wrist[:, 1] - wrist[:, 1].mean())
        rest[:, 2] = (
            p[:, 2]
            - [0.232, 0.218, 0.197, 0.159, 0.181, 0.177][i]
            + 0.25 * (wrist[:, 2] - wrist[:, 2].mean())
        )
        lifted = np.asarray(
            [
                [0.232, -0.413, -0.034],
                [0.253, -0.163, -0.192],
                [-0.146, -0.327, -0.103],
                [0.132, -0.249, 0.069],
                [-0.209, -0.257, 0.125],
                [-0.272, -0.267, -0.111],
            ]
        )[i]
        pulse = np.array(
            [
                [0.028, -0.054, 0.087],
                [0.014, -0.023, 0.042],
                [0.019, -0.01, 0.058],
                [-0.011, -0.018, 0.048],
                [0.027, 0.012, 0.074],
                [0.012, -0.015, 0.037],
            ]
        )[i]
        # Keep a little of the captured wrist arc, particularly through
        # the change of direction. Raise the forearm before the hand.
        q = p + lifted + pulse * call[:, None] + 0.132 * (wrist - np.mean(wrist, axis=0))
        desired = rest + (q - rest) * gain[:, None]
        desired[:, 1] -= (0.078 if i == 5 else 0.103) * np.sin(pi * gain)
        if i == 5:
            desired[:, 0] -= 0.030 * bell(t - 1.347, 0.434)
        return desired, gain

    def open_palm(self, s, last, rise):
        i = self.index
        lead = unit(last)
        rest = unit(0.527 * lead + [0.0, 0.0, -0.473])
        gesture = np.asarray(
            [
                [0.236, -0.902, 0.364],
                [0.02, -0.45, -0.86],
                [0.867, -0.341, 0.317],
                [-0.624, -0.061, 0.793],
                [0.22, -0.251, 0.962],
                [0.686, -0.437, -0.72],
            ]
        )[i]
        ray = unit(0.476 * lead + 0.524 * gesture)
        direction = unit(rest + (ray - rest) * rise[:, None])
        # Parallel transport of the thumb axis avoids the pole at a
        # vertical gesture. Distribute roll in the forearm below.
        aim0 = frame(-rest, vec(s * 0.166, -1.0, -0.028 + 0.0 * self.u))
        wrist = aim(rest, direction) @ aim0
        reference = np.array(
            [
                [0.916, 0.147, 0.213],
                [0.157, -0.991, 0.039],
                [-0.256, -0.076, 1.0],
                [0.686, -0.269, 0.669],
                [0.209, -1.0, -0.173],
                [-0.509, -0.14, 0.623],
            ]
        )[i]
        salute = frame(-direction, reference)
        roll = np.unwrap(twist(wrist, salute, direction))
        roll -= np.around(np.median(roll[rise > 0.9]) / (2 * pi)) * 2 * pi
        return around(direction, roll * rise) @ wrist

    def arm(self, s):
        who = self.who
        i = self.index
        tag = side(s)
        sh = "Clavicle" + tag
        b = "Arm" + tag
        c = "Forearm" + tag
        d = "Twist" + tag
        grip = "handle" + tag in self.data
        typing = self.desk and (i in (0, 1, 2) or s < 0)
        gesture = self.desk and not typing
        h = Hand(who, s, self.shot, self.F).perform(grip, typing, gesture)
        self.hands[tag] = h
        wrist = self.move("Hand" + tag)
        lift = self.lift if grip else 0.0
        if grip:
            desired, palm = self.lift_mug(s, h)
        elif typing:
            desired, palm = self.keyboard(s, h, wrist)
        elif self.seated and not self.desk:
            # Rest the other arm on the table and keep the cuff off the plate.
            desired = vec(
                s * (0.224 + 0.023 * self.lift) + 0.411 * (wrist[:, 0] - s * 0.229),
                -0.292 + 0.488 * (wrist[:, 1] + 0.328),
                (0.838 if who == "Senior" else 0.816) + 0.243 * (wrist[:, 2] - 0.84),
            )
            phase = self.phase * 0.719
            palm = (
                zr(-s * (0.341 + 0.094 * self.lift + 0.042 * np.sin(phase)))
                @ xr(0.064 + 0.056 * np.cos(phase))
                @ yr(-s * (1.153 + 0.126 * np.sin(0.69 * phase)))
            )
            if self.fit_keys:
                with np.load(Path(__file__).with_name("data") / "table.npz") as pads:
                    desired[:, 2] += pads[who]
        elif gesture:
            waving = ease(0.84, 1.213, wrist[:, 2])
            desired = lowpass(wrist, 2)
            desired[:, 1] += 0.039
            desired[:, 2] = 0.84 + np.maximum(0.0, desired[:, 2] - 0.795) * 0.776
            desired[:, 0] += 0.034 * waving
            palm = None
        elif self.toast:
            desired, rise = self.invitation(wrist, s)
            palm = None
        elif self.walk:
            desired = wrist.copy()
            desired[:, 0] = s * 0.259 + 0.36 * (wrist[:, 0] - s * 0.24)
            desired[:, 2] += 0.082
            palm = None
        else:
            high = i in (2, 5)
            desired = wrist.copy()
            desired[:, 0] = wrist[:, 0] * 0.51 + s * (0.128 if not high else 0.152)
            if self.toast and high:
                desired[:, 0] += s * 0.159
                desired[:, 1] += 0.064
                desired[:, 2] -= 0.128
            elif self.toast:
                desired[:, 0] *= 0.853
                desired[:, 2] += 0.073
                desired[:, 1] += 0.073
            palm = None
        start = self.joint(sh)
        span = self.bone(sh)
        upper = self.R["Chest"]
        free = mul(upper, span)
        reach = desired - start - free
        # Elevate and protract the shoulder around the sternoclavicular
        # joint. Keep the moving scapula under the shirt yoke.
        forward = np.clip(-reach[:, 1] * 2.41, 0, 1)
        up = np.clip((reach[:, 2] + 0.213) / 0.48, 0, 1)
        drive = 0.287 * forward + 0.237 * up + 0.071 * lift + 0.042 * np.cos(self.phase)
        lift_shoulder = 0.747 * up + 0.098 * lift - 0.039 + 0.064 * np.sin(self.phase + s * 0.61)
        if self.toast:
            # A wide collar bone in the older cast should not produce a
            # larger shrug. Limit elevation by arc length for the wearer.
            gain = np.clip(0.164 / self.L(sh), 0.678, 1.049)
            lift_shoulder = (
                0.385 * gain * up + 0.044 * lift - 0.018 + 0.033 * np.sin(self.phase + s * 0.61)
            )
            drive = drive * (0.859 if i in (2, 5) else 0.942)
            smile_peak = bell(self.u - [0.563, 0.358, 0.646, 0.292, 0.47, 0.537][i], 0.097)
            lift_shoulder += gain * (0.076 if grip else 0.162) * smile_peak
            if i in (3, 4):
                drive += 0.064 * smile_peak
        delta = vec(0.0, -drive, lift_shoulder)
        direction = unit(free + delta * self.L(sh))
        self.place(sh, aim(free, direction) @ upper)
        root = self.joint(b)
        l1 = self.L(b)
        l2 = self.L(c) + self.L(d)
        hand_on_chest = self.toast and not grip and i == 3
        if (self.seated and not self.desk and not grip) or gesture or hand_on_chest:
            # Let a wrist come a little forward as it slides on the table
            # or drops from a wave. Preserve space for the flexor crease
            # between the inside of the forearm and a gathered sleeve.
            delta = desired - root
            reach = np.sqrt(
                l1 * l1
                + l2 * l2
                + 2
                * l1
                * l2
                * np.cos(np.deg2rad(103.5 if gesture else 109.5 if hand_on_chest else 113.0))
            )
            depth = np.sqrt(np.maximum(0.0004, reach**2 - delta[:, 0] ** 2 - delta[:, 2] ** 2))
            short = lowpass(depth + delta[:, 1], 4)
            desired[:, 1] -= 0.5 * (short + np.hypot(short, 0.036))
        trace = self.move("Elbow" + tag) - self.move("ClavicleTip" + tag)
        pole = unit(trace) * 0.618 + np.array([s * 0.569, 0.328, -0.57])
        if grip:
            pole = unit(trace) * 0.453 + np.array([s * 0.481, 0.551, -0.842])
            if self.toast and i in (2, 5):
                pole[:, 0] += s * 0.416 * (1.0 - lift)
            if self.shot == "11" and i in (1, 2):
                pole[:, 0] -= s * (0.339 + 0.866 * lift)
        elif gesture:
            pole = unit(trace) * 0.409 + np.array([s * 0.358, 0.693, -1.0])
        elif self.toast:
            sideward = [0.328, 0.327, 0.834, 0.64, 0.436, 0.944][i]
            pole = unit(trace) * 0.324 + np.array([s * sideward, 0.992, -0.742])
            pole[:, 2] -= 0.467 * rise
        elif self.walk:
            pole = unit(trace) * 0.53 + np.array([s * 0.25, 1.0, -0.37])
        elif self.desk or self.seated:
            pole = unit(trace) * 0.275 + np.array([s * 0.262, 0.281, -1.321])
        if self.desk and i == 2:
            pole[:, 0] += s * 0.095
        mid, tip = triangle(root, desired, l1, l2, pole, 0.992, 0.279)
        if self.toast and grip:
            # The post stays nearly vertical. Bring the elbow onto the
            # outside branch of the reach circle to reduce deviation at
            # the wrist. Preserve both the wrist and grasp targets.
            ray = unit(tip - root)
            center = root + ray * dot(mid - root, ray)[:, None]
            vertical = unit([0.0, 0.0, 1.0] - ray * ray[:, 2:3])
            lateral = unit(np.cross(vertical, ray)) * s
            old = unit(mid - center)
            radius = length(mid - center)
            span = np.maximum(0.00001, radius * vertical[:, 2])
            required = (tip[:, 2] - l2 * 0.558 - center[:, 2]) / span
            current = dot(old, vertical)
            delta = required - current
            slope = current + 0.5 * (delta + np.hypot(delta, 0.061))
            tilt = np.clip(slope, -0.997, 0.994)
            direction = vertical * tilt[:, None] + lateral * np.sqrt(1.0 - tilt**2)[:, None]
            weight = ease(0.206, 0.549, self.lift)
            mid = center + radius[:, None] * unit(old + (direction - old) * weight[:, None])
        if self.seated and not self.desk and not grip:
            # Elbow swivel at a table. Preserve both segment lengths and
            # the hand target. The arm remains on the *outside* branch
            # of the circle, with enough room for a full lantern sleeve.
            ray = unit(tip - root)
            center = root + ray * dot(mid - root, ray)[:, None]
            up = unit([0.0, 0.0, 1.0] - ray * ray[:, 2:3])
            flank = unit(np.cross(up, ray)) * s
            r = length(mid - center)
            free_height = mid[:, 2]
            rest = [0.799, 0.798, 0.829, 0.811, 0.793][i]
            extra = rest - free_height
            high = free_height + 0.5 * (extra + np.hypot(extra, 0.0085))
            sine = np.clip((high - center[:, 2]) / (r * up[:, 2]), -0.997, 0.997)
            mid = center + r[:, None] * (
                up * sine[:, None] + flank * np.sqrt(1.0 - sine * sine)[:, None]
            )
        first = mid - root
        last = tip - mid
        # Locate the elbow crease with a stable hinge, sharing the rotation
        # about the ulna over both forearm segments.
        hinge = -unit(np.cross(first, last))
        swing = aim(self.bone(b), first)
        reference = unit(np.cross(first, np.cross(mul(swing, [1.0, 0.0, 0.0]), first)))
        turn = np.unwrap(
            np.arctan2(dot(unit(first), np.cross(reference, hinge)), dot(reference, hinge))
        )
        turn -= np.round(np.median(turn) / (2 * pi)) * (2 * pi)
        b_rot = around(unit(first), np.clip(turn, -0.86, 0.86) * 0.633) @ swing
        self.place(b, b_rot)
        fore = aim(mul(b_rot, self.bone(c)), last) @ b_rot
        if gesture:
            direction = unit(
                0.688 * unit(last) + 0.312 * vec(-0.181, -0.84 + 1.444 * waving, 1.427 * waving)
            )
            thumb = vec(-1.0, 0.142 * np.sin(self.phase), 0.046)
            palm = frame(-direction, thumb) @ yr(-0.192 + 0.221 * np.sin(self.phase * 1.63))
        if self.toast and not grip:
            palm = self.open_palm(s, last, rise)
        if self.toast and grip:
            # The fingers can turn around a vertical cylindrical handle.
            # The glass itself keeps the authored tilt.
            a = mul(T(palm), unit(last))
            angle0 = np.arctan2(a[:, 0], -a[:, 1])
            palm = palm @ zr(0.71 * np.tanh(angle0 / 0.911) * self.lift)
        if palm is None:
            reach = unit(last)
            down = np.array([0.0, 0.0, -1.0])
            ray = unit(0.527 * reach + 0.473 * down)
            if who == "Host" and self.shot == "11":
                ray = unit(0.627 * reach + [0.0, -0.393, 0.081])
            normal = vec(s * 0.166, -1.0, -0.028 + 0 * self.u)
            if who == "Host" and self.shot == "11":
                normal = np.broadcast_to(np.array([0.086, 0.0, 1.0]), ray.shape)
            palm = frame(-ray, normal) @ yr(s * 0.089)
        palm = np.broadcast_to(palm, self.base.shape)
        desired_hand = palm @ h.basis @ h.B
        axis = unit(last)
        align = aim(mul(desired_hand, self.bone(d)), last) @ desired_hand
        roll = np.unwrap(twist(fore, align, axis))
        roll = roll - np.round(np.median(roll) / (2 * pi)) * (2 * pi)
        if (self.toast and not grip) or gesture:
            # A palm travelling from the hip to the shoulder crosses the
            # vertical. Choose a forearm roll on the anatomical branch,
            # then keep the intended central knuckle direction.
            if gesture:
                target = roll - 0.5 * (roll - 1.405 + np.hypot(roll - 1.405, 0.091))
            elif i == 4:
                target = 0.317 + 0.532 * rise + 0.057 * np.sin(self.phase)
            elif i == 0:
                target = -0.416 - 0.873 * rise + 0.056 * np.sin(self.phase)
            else:
                target = np.clip(roll, -1.426, 1.426)
            palm = around(-palm[:, :, 1], target - roll) @ palm
            desired_hand = palm @ h.basis @ h.B
            roll = twist(fore, aim(mul(desired_hand, self.bone(d)), last) @ desired_hand, axis)
            assert np.max(abs(roll - target)) < 0.23
        self.place(c, around(axis, roll * 0.294) @ fore)
        self.place(d, around(axis, roll * 0.864) @ fore)
        h.apply(self, palm)
        if grip:
            self.props[tag] = rigid(self.holds[tag], tip - mul(palm, h.off))
        self.tips[tag] = tip
        self.stats[tag] = {
            "kind": "grip" if grip else "typing" if typing else "wave" if gesture else "free",
            "target_change_mm": round(float(length(tip - desired).max() * 1000), 3),
            "elbow_deg": np.round(np.rad2deg(np.percentile(angle(first, last), [0, 100])), 2).tolist(),
            "wrist_deg": np.round(
                np.rad2deg(np.percentile(angle(last, -palm[:, :, 1]), [0, 100])), 2
            ).tolist(),
            "roll_deg": np.round(np.rad2deg(np.percentile(roll, [0, 100])), 2).tolist(),
        }

    def keyboard(self, s, h, wrist):
        # Metres in the laptop frame, evaluated in the same space as the
        # keyboard caps. The wrist floats above the near edge.
        u = self.u
        k = h.unit
        yaw = -s * 0.228 + 0.024 * np.sin(self.phase * 1.24)
        palm = zr(yaw) @ xr(0.061 + 0.017 * np.cos(self.phase)) @ yr(-s * 1.536)
        ends = h.paths[:, 1:, -1]
        fingers = mul(palm[:, None], ends)
        top = 0.759
        x = s * (0.14 if self.who == "Senior" else 0.121 if self.index < 3 else 0.096) + 0.52 * (
            wrist[:, 0] - wrist[:, 0].mean()
        )
        y = -0.519 - lowpass(fingers[:, 1, 1], 8) + 0.372 * lowpass(wrist[:, 1] - wrist[:, 1].mean(), 3)
        height = top - np.min(fingers[..., 2], axis=-1) + 0.0124 * k
        height = lowpass(height, 1)
        if self.key_sheet is not None:
            height += self.key_sheet[self.who + side(s)][:, 0]
        elif self.fit_keys:
            with np.load(Path(__file__).with_name("data") / "keys.npz") as keys:
                height += keys[self.who + side(s)][:, 0]
        return vec(x, y, height), palm

    def focus(self, gaze, height):
        """Aim both eyes relative to the animated skull, including its actual roll."""
        shot = self.shot
        t = self.t
        i = self.index
        R = self.world[:, :3, :3] @ self.R["Skull"]
        origin = point(self.world, self.at("Skull", 1)) - R[:, :, 1] * (
            self.c.zoom * self.c.unit * 113.0
        )
        if self.toast:
            center = vec(0.037, -3.731, 1.469)
            # A glance at a friend before turning out toward the viewer.
            partner = np.array(
                [
                    [-0.82, 0.031, 1.562],
                    [-0.249, 0.037, 1.56],
                    [-0.247, 0.047, 1.582],
                    [-0.862, 0.118, 1.547],
                    [0.344, 0.178, 1.454],
                    [0.971, 0.152, 1.437],
                ]
            )[i]
            # Return the turn of the head with slightly faster saccades.
            # The two pairs at the ends exchange a second look on the
            # sustained note, then land on the group again at different times.
            close = vec([0.122, -0.703, 0.088, -0.722, 0.883, 0.879][i], -1.721, 1.449)
            turn = ease(1.291 + 0.039 * i, 0.863 + 0.027 * i, t)
            side = [0.807, 0.926, 0.817, 0.914, 0.951, 0.827][i]
            exchange = np.array(
                [
                    [0.407, 0.08, 1.458],
                    [-1.38, 0.044, 1.497],
                    [-0.312, -0.061, 1.581],
                    [-0.746, 0.087, 1.544],
                    [1.573, 0.14, 1.523],
                    [0.964, 0.193, 1.452],
                ]
            )[i]
            a, b = [
                (3.08, 4.016),
                (4.406, 5.293),
                (4.101, 4.734),
                (4.063, 5.009),
                (4.593, 5.411),
                (4.272, 4.891),
            ][i]
            again = 0.785 * ease(a - 0.133, a + 0.051, t) * ease(b + 0.117, b - 0.075, t)
            portrait = [3.415, 1.98, 3.717, 2.12, 2.743, 2.574][i]
            cu = (
                0.771
                * ease(portrait - 0.54, portrait - 0.362, t)
                * ease(portrait + 0.49, portrait + 0.257, t)
            )
            target = (
                center
                + (partner - center) * (side * turn)[:, None]
                + (exchange - center) * again[:, None]
                + (close - center) * cu[:, None]
            )
        elif shot == "11":
            if i == 5:
                return gaze, height
            h = ease(1.127, 1.674, t) * ease(2.919, 2.483, t)
            turn = ease(2.712 + 0.068 * i, 2.976 + 0.077 * i, t)
            start = np.array(
                [
                    [-0.463, -0.509, 1.131],
                    [0.339, 0.083, 1.204],
                    [-0.338, 0.051, 1.166],
                    [-0.429, 0.404, 1.193],
                    [0.447, 0.413, 1.221],
                ]
            )[i]
            end = np.array(
                [
                    [0.492, -0.493, 1.153],
                    [-0.461, -0.476, 1.147],
                    [0.457, -0.443, 1.156],
                    [0.013, 0.621, 1.322],
                    [-0.057, 0.714, 1.327],
                ]
            )[i]
            aim = start + (end - start) * turn[:, None]
            target = aim + ([0.0, 0.0, 1.056] - aim) * h[:, None]
        elif self.desk:
            rise = ease(0.664 + 0.102 * i, 1.186 + 0.119 * i, t) * ease(4.183, 3.448 + 0.074 * i, t)
            desk = origin.copy()
            desk[:, 0] *= 0.23
            desk[:, 2] = 0.892
            companion = np.array(
                [
                    [-0.822, -0.346, 1.226],
                    [0.844, -0.32, 1.162],
                    [-0.828, 0.782, 1.126],
                    [0.865, 0.792, 1.215],
                    [-0.82, 0.158, 1.283],
                ]
            )[i]
            target = desk + (companion - desk) * rise[:, None]
            if i == 3:
                turn = ease(0.729, 1.211, t) * ease(2.791, 2.14, t)
                target += ([-0.109, 1.34, 1.387] - target) * turn[:, None]
        else:
            target = origin + vec(
                3.5, 2.976 * bell(t - 2.431, 1.317), -0.928 + 2.223 * bell(t - 2.537, 0.961)
            )
        ray = unit(mul(T(R), target - origin))
        x = np.arctan2(ray[:, 0], -ray[:, 1])
        z = np.arcsin(np.clip(ray[:, 2], -1.0, 1.0))
        return (
            0.841 * np.tanh(x / 0.483) + 0.211 * gaze,
            0.054 + 0.866 * np.tanh(z / 0.359) + 0.155 * height,
        )

    def expression(self):
        # Japanese and English consonant closures come from the original
        # recorded mix. Offset reactions instead of copying the lead's face.
        t = self.t
        i = self.index
        shot = self.shot
        beat = 0.016 * (i % 3)
        samples = np.array([articulation(shot, max(0.0, x - beat)) for x in t]).T
        jaw, stretch, purse, seal, up, down = samples
        if i:
            vocal = np.zeros(self.F)
            if self.toast or (shot == "11" and i != 5):
                vocal = ease(2.407, 2.283, t) * [1, 0.97, 0.724, 0.921, 0.929, 0.882][i]
        else:
            vocal = np.ones(self.F)
        smile = 0.533 + 0.095 * np.sin(self.phase * 0.813)
        laugh = np.zeros_like(t)
        gaze = np.zeros_like(t)
        height = np.zeros_like(t)
        lift = 0.071 + 0.095 * np.cos(self.phase * 0.641)
        squint = np.zeros_like(t)
        if shot == "11":
            clicks = [0.641, 2.465, 3.906]
            reach = ease(1.23, 1.93, t) * ease(3.39, 2.602, t)
            gaze = [0.218, 0.461, -0.417, -0.134, 0.215, 0.212][i] * (1 - 0.584 * reach)
            gaze -= 0.431 * (1 - ease(0.32, 0.417, t)) if not i else 0
            height = 0.113 - 0.407 * reach
            laugh = bell(t - 2.813 - 0.109 * i, 0.574) * (0.14 if not i else 0.82)
            smile += 0.191 * reach
            squint = bell(t - 2.812 - 0.126 * i, 0.296) if i in [2, 3, 5] else squint
            lift += 0.23 * bell(t - 0.794, 0.433)
        elif shot == "19":
            clicks = [0.427, 1.73, 3.152, 4.508]
            rise = ease(0.815 + 0.081 * i, 1.319 + 0.118 * i, t) * ease(4.298, 3.718, t)
            wave = rise if i in [0, 3, 4] else 0.46 * rise
            gaze = (
                (0.033 + 0.414 * np.sign(np.cos(1.16 * i + 0.61)) * wave) if i else 0.378 * rise - 0.206
            )
            height = -0.543 + 0.807 * wave
            smile = 0.123 + 0.653 * wave
            laugh = bell(t - 2.147 - 0.15 * i, 0.439) * 0.854 if i in [3, 4] else laugh
            lift = -0.146 + 0.432 * rise
            if i == 3:
                squint = 0.818 * bell(t - 2.104, 0.17)
                laugh = 0.836 * bell(t - 2.166, 0.342)
            if i == 4:
                squint = 0.929 * bell(t - 2.826, 0.154)
                laugh = 0.936 * bell(t - 2.756, 0.418)
        elif self.toast:
            clicks = [0.607, 2.412, 4.263, 5.615]
            react = bell(t - 2.956 - 0.137 * i, 0.747)
            gaze = [-0.174, 0.156, -0.38, 0.454, -0.387, -0.41][i] * (1.0 - ease(0.48, 1.143, t))
            gaze += 0.162 * np.sin(self.phase * 0.363) - 0.111 * np.tanh(7 * np.sin(0.91 * self.phase))
            height = 0.093 + 0.096 * react
            # A held smile, a short chuckle and a breath have different
            # timing. In the wide angle everyone can be read at once.
            echo, span, gain, tail = [
                (4.31, 0.62, 0.02, 0.0),
                (4.11, 0.46, 0.527, 0.51),
                (4.371, 0.576, 0.686, 0.136),
                (5.173, 0.518, 0.772, 0.061),
                (4.168, 0.583, 0.611, 0.678),
                (5.16, 0.715, 0.863, 0.084),
            ][i]
            after = gain * bell(t - echo, span) + tail * bell(t - 5.413, 0.329)
            laugh = [0.023, 1.0, 0.945, 0.859, 1.021, 0.914][i] * (0.986 * react + after)
            if i:
                laugh += 0.229 * bell(t - 2.51 - 0.046 * i, 0.535)
            if i == 2:
                # The elder's eyes crinkle shut as he crests the laugh.
                react = bell(t - 3.669, 0.692)
            smile += 0.234 * ease(0.123, 1.92, t)
            lift += 0.27 * bell(t - 1.61, 0.651) + 0.076 * react
            if i in [1, 2, 4, 5]:
                squint = bell(t - 2.814 - 0.119 * i, 0.409)
            if i == 2:
                squint = bell(t - 3.671, 0.553)
            if i == 3:
                squint = 0.971 * bell(t - 2.31, 0.212)
            if i == 4:
                squint = 0.937 * bell(t - 3.022, 0.259)
                laugh += 0.113 * bell(t - 2.857, 0.234)
            if i == 5:
                squint = 0.978 * bell(t - 3.257, 0.297)
                laugh -= 0.133 * bell(t - 2.661, 0.331)
            if i in (2, 3, 4, 5):
                squint += 0.934 * bell(
                    t - [0.0, 0.0, 4.539, 5.279, 4.151, 5.009][i],
                    [0.1, 0.1, 0.266, 0.253, 0.228, 0.281][i],
                )
            if i in (1, 3, 4):
                smile += 0.111 * after - 0.172 * bell(t - echo + 0.731, 0.39)
                lift += 0.129 * bell(t - echo + 0.434, 0.322)
        else:
            clicks = [0.686, 2.041, 4.597]
            gaze = 0.182 + 0.264 * (ease(1.153, 1.33, t) - ease(3.582, 3.812, t))
            height = 0.024 + 0.316 * bell(t - 2.797, 0.71)
            smile = 0.215 + 0.118 * np.sin(self.phase * 0.841) + 0.271 * ease(3.923, 5.278, t)
            lift = 0.094 + 0.238 * bell(t - 2.513, 0.478)
        blink = np.zeros_like(t)
        for j, c in enumerate(clicks):
            center = c + 0.119 * i + 0.099 * np.sin(2.273 * j + 1.615 * i)
            if self.toast and i == 5 and j == 1:
                center = 3.281
            if self.toast and i == 4 and j == 1:
                center = 3.027
            d = t - center
            # A laugh already closes the lids. A separate automatic blink
            # would let the eyes flash open for only two or three frames.
            if np.any((abs(d) < 0.39) & (squint > 0.7)):
                continue
            close = ease(-0.087, -0.012, d) * ease(0.124, 0.011, d)
            blink = np.maximum(blink, close)
        # Hold a strong laughing crescent briefly and avoid lingering
        # half shut through the entire arc of a reaction.
        blink = np.maximum(blink, smooth((squint - 0.359) / 0.376))
        # A late opening and nasal closures shape the top lip too.
        amount = 1.0 - 0.287 * int(self.walk)
        opened = (0.993 * jaw + 0.042 * up + 0.044 * down) * vocal * amount
        opened += vocal * 0.123 * stretch * (1.0 - purse)
        opened += (1.0 - vocal) * (0.022 + 0.029 * np.cos(self.phase) ** 2 + laugh)
        opened *= 1.0 - vocal * smooth((seal - 0.685) / 0.295)
        opened, self.closures = close_lips(shot, beat, t, opened, vocal)
        contact = smooth((0.181 - opened) / 0.18) * smooth((lowpass(seal) - 0.09) / 0.44) * vocal
        contact[opened == 0] = 1.0
        smile *= 1.0 - 0.714 * purse * vocal - 0.316 * seal * vocal
        smile = lowpass(smile)
        gaze, height = self.focus(gaze, height)
        cheek = 0.084 + 0.424 * smile + 0.285 * laugh + 0.491 * squint
        if self.who == "Senior" and shot == "11":
            # As the lower eyelids rise, shift attention from the base
            # to the upper lip of the mug. Blend the limit through the nod.
            floor = -0.526 + 0.654 * np.minimum(cheek, 1.0)
            height = floor + 0.077 * np.logaddexp(0.0, (height - floor) / 0.077)
        values = {
            "jaw": opened,
            "press": contact,
            "smile": smile + 0.134 * laugh,
            "cheek": cheek,
            "blink": blink,
            "brows": lift + 0.229 * opened - 0.246 * blink + 0.087 * stretch * vocal,
            "look_x": gaze
            + 0.027 * np.sin(self.phase * 1.09)
            + 0.043 * np.tanh(9 * np.sin(self.phase * 0.82)),
            "look_up": height + 0.033 * np.sin(self.phase * 1.22),
            "round": lowpass(purse * vocal * (0.834 if self.walk else 0.792)),
            "wide": lowpass(stretch * vocal * 0.826 + 0.201 * laugh),
            "asym": 0.344 * np.sin(0.712 * self.phase) + 0.117 * np.cos(0.344 * self.phase + i),
        }
        self.controls = {
            k: np.clip(v, -1.0 if k in ("brows", "look_x", "look_up", "asym") else 0.0, 1.0)
            for k, v in values.items()
        }

    def check(self):
        assert len(self.R) == len(self.rest) == 51, (len(self.R), len(self.rest))
        err = 0.0
        jump = 0.0
        for k, q in self.rest.items():
            r = self.R[k]
            assert np.isfinite(self.D[k]).all()
            assert abs(np.linalg.det(r) - 1).max() < 1.0e-5, k
            err = max(err, np.abs(length(self.at(k, 1) - self.at(k)) - self.L(k)).max())
            step = np.rad2deg(length(rotvec(r[1:] @ T(r[:-1]))))
            if np.max(step) > jump:
                jump = np.max(step)
                worst = k
        self.stats["max_bone_error_mm"] = float(err * 1000)
        self.stats["max_angle_step_deg"] = round(float(jump), 2)
        self.stats["fastest_bone"] = worst


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    report = {}
    for f in sorted(folder.glob("*-*.npz")):
        shot, who = f.stem.split("-")
        take = Take(folder, shot, who)
        report[f.stem] = take.stats
        print(f.stem, json.dumps(take.stats), flush=True)
    (folder / "joints.json").write_text(json.dumps(report, indent=2) + "\n")
