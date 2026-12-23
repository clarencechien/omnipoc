"""Retime the existing OpenXR reaction performances to each real handle path."""

from pathlib import Path
import json

import numpy as np

from toast_performance import performance
from handpose import STEIN_RADIUS, post_size
from joints import point
from xr_acting import CUTS, BEATS, rising, window

# First high point of the toast, in source frames (one-based).
ACCENT = dict(Lead=57, Junior=54, Senior=66, Bob=63, Pony=54, Host=69)


# Head starts and cuts are independent of the production master edit.
# Each actor has 38 consecutive frames. Keep enough of the lift and settle.
START = dict(Bob=-30, Junior=-31, Pony=-29, Lead=-31, Senior=-29, Host=-29)


def frames(who):
    first = ACCENT[who] + START[who]
    return range(first, first + 38)


def acting(work, who, *, improved=True):
    t = performance(work, who, improved=improved)
    hand = next(iter(t.props))
    sign = 1 if hand == ".L" else -1
    f = np.arange(1, t.F + 1)
    x = f - ACCENT[who]
    src = json.loads(Path(__file__).with_name("xr-curves.json").read_bytes())["actors"][who]
    lo, hi = CUTS[who]
    peak = lo + BEATS[who][2]
    phase = np.interp(x, [-37, -16, 0, 15, 41], [lo, peak - 11, peak, peak + 9, hi])
    ch = {k: np.interp(phase, np.arange(1, len(a) + 1), a) for k, a in src.items()}
    # Compress the listening blinks only, keeping the long laugh closures.
    # Stretching a short reaction to match the arm path made these look sleepy.
    if who in ("Bob", "Junior", "Lead"):
        mid = {"Bob": -25, "Junior": -11, "Lead": -17}[who]
        limit = -11 if who == "Bob" else 4
        src_tick = np.minimum(mid + (x - mid) * 2.22, limit)
        for k in ("blink", "close_l", "close_r"):
            ch[k] = np.where(x < limit, np.interp(src_tick, x, ch[k]), ch[k])
    ch["jaw"] *= rising(ch["jaw"], 0.058, 0.153)
    ch["asym"] *= 0.87
    if who in ("Bob", "Pony"):
        ch["smile"] *= 0.92 + 0.08 * rising(ch["jaw"], 0.06, 0.51)
        ch["jaw"] *= 0.93
    ch["jaw"] *= rising(ch["jaw"], 0.005, 0.024)
    for side, delay in [("l", 1.7), ("r", 1.2)]:
        k = "apple_" + side
        ch[k] = np.clip(0.25 * ch[k] + 0.81 * np.interp(f - delay, f, ch[k]), 0, 1)
        ch["inner_" + side] *= 0.77
    # The actor checks the rim, finds the other guest, then lets the eyes
    # lead back to the glass for the answering gesture. Rotate into skull space.
    head = t.at("Skull", 1)
    guest = np.broadcast_to([-sign * 0.29, -1.74, 0.0], head.shape).copy()
    guest[:, 2] = np.median(head[:, 2]) + 0.032
    _, height, span = post_size(who)
    rim = point(
        t.props[hand],
        np.array([-sign * (STEIN_RADIUS + span), 0, max(89.0, height + 21.2)]) * 0.001,
    )
    follow = 0.64 * (1 - rising(x, -29, -22)) + 0.37 * window(x, 8, 13, 17, 23)
    ray = np.einsum("fji,fj->fi", t.R["Skull"], guest - head + follow[:, None] * (rim - guest))
    yaw = np.arctan2(ray[:, 0], -ray[:, 1])
    pitch = np.arctan2(ray[:, 2], np.linalg.norm(ray[:, :2], axis=1))
    ch.update(
        press=1 - rising(ch["jaw"], 0, 0.055),
        brows=0.038 + 0.14 * (ch["outer_l"] + ch["outer_r"]) - 0.064 * ch["cheek"],
        look_x=0.66 * np.tanh(1.82 * yaw),
        look_up=0.074 + 0.50 * np.tanh(2.73 * pitch),
        wide=0.035 * ch["smile"],
        round=np.zeros(t.F),
    )
    t.controls.update(ch)
    return t
