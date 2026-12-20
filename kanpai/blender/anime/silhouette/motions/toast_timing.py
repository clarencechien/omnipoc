"""Acting pass for the retargeted toast. All timing values are in real seconds."""

from math import exp
import numpy as np
from mathutils import Matrix, Vector

DURATION = 3.6


def phase(t, center, width):
    return exp(-(((t - center) / width) ** 2))


def timing(count):
    # Spread the fast return in Drink over a longer arc. Smooth the
    # piecewise rates before sampling the source joint rotations.
    t = np.linspace(0, DURATION, count)
    knots = [0, 0.24, 0.57, 0.90, 1.46, 1.88, 2.08, 2.36, 2.61, 2.91, 3.25, 3.6]
    keys = [0, 0.16, 0.386, 0.65, 1.20, 1.76, 1.97, 2.107, 2.223, 2.323, 2.65, 3.0]
    w = np.exp(-((np.arange(-6, 7) / 3.4) ** 2))
    extended = np.interp(np.arange(-6, count + 6) * DURATION / (count - 1), knots, keys)
    sample = np.convolve(extended, w / w.sum(), mode="valid")
    sample = (sample - sample[0]) / (sample[-1] - sample[0]) * 3
    return t, sample


def posture(t, root, head):
    # Anticipation, weight on the forward foot and a smaller rebound
    # at the end. Hip translation and torso rotation peak separately.
    dip = phase(t, 0.285, 0.155)
    step = phase(t, 1.37, 0.78)
    settle = phase(t, 2.83, 0.34)
    push = phase(t, 1.10, 0.47)
    turn = 0.123 * phase(t, 1.43, 0.94) - 0.065 * dip - 0.061 * settle
    lean = 0.064 * push - 0.039 * settle
    roll = -0.035 * step + 0.023 * phase(t, 2.6, 0.39)
    R = Matrix.Rotation
    m = root @ R(turn, 4, "Z") @ R(lean, 4, "X") @ R(roll, 4, "Y")
    m.translation += Vector(
        (
            0.012 * dip - 0.034 * step + 0.014 * settle,
            -0.031 * push + 0.013 * settle,
            -0.016 * dip + 0.006 * step - 0.009 * settle,
        )
    )
    nod = 0.078 * phase(t, 1.09, 0.123) - 0.069 * phase(t, 1.42, 0.26) + 0.05 * phase(t, 2.85, 0.25)
    h = head @ R(nod - lean * 0.74, 4, "X") @ R(-turn * 0.7 + 0.067 * phase(t, 0.6, 0.3), 4, "Y")
    return m, h, turn


def counter(t):
    # Free arm continues its small pendulum after the chest reverses.
    return Vector(
        (
            0.012 * phase(t, 1.29, 0.42),
            0.056 * phase(t, 1.37, 0.6) - 0.041 * phase(t, 2.81, 0.37),
            0.002,
        )
    )


def expression(t):
    smile = exp(-(((t - 1.6) / 1.075) ** 4))
    cue = phase(t, 0.95, 0.221)
    close = phase(t, 0.29, 0.054) + phase(t, 2.52, 0.065)
    glance = phase(t, 0.19, 0.26) + phase(t, 2.84, 0.29)
    return dict(
        jaw=0.032 + 0.154 * smile + 0.26 * cue - 0.082 * phase(t, 1.71, 0.26),
        blink=close + 0.13 * phase(t, 1.34, 0.19),
        look_up=0.136 - 0.60 * glance,
        look_x=0.24 - 0.54 * glance - 0.061 * phase(t, 1.8, 0.26),
        brows=0.05 + 0.37 * cue + 0.095 * smile - 0.122 * close,
        wide=0.26 * smile,
        round=0.0,
        smile=0.17 + 0.43 * smile + 0.11 * phase(t, 1.64, 0.291) + 0.075 * phase(t, 3.32, 0.34),
    )
