"""Let the paper peel behind the wrists as five colleagues turn to high-five.

Only shot 20 uses the wide board. Keep the characters and each column's
release times. Work in metres, in the board's world frame.
"""

import numpy as np
from joints import point, smooth
from score import LENGTH, FPS

NAME = "peel at the board v2"
CAST = ("Bob", "Junior", "Lead", "Pony", "Senior")
FACE = 1.760
BASE = 1.740
TOP = 0.00075
# Each paper slip is .214 x .163 m with a turned-up bottom edge.
CURL = 0.011
FALL = 0.164
REACH = 0.197
HOLD = 1.556
COUNT = 90
N = LENGTH["20"]


def geometry():
    return dict(
        action=NAME,
        board_mm=round(1000 * FACE),
        leaves=COUNT,
        release_window=2,
        tray_mm=round(TRAY_HALF * 2000),
    )


def profile():
    return dict(geometry(), lens=dict(hold=HOLD_THROUGH, restore=AT_MARK, pull=PULL, lower=LOWER))


def require(k, settings):
    if k == "20" and (not settings or any(c.get("notices") != profile() for c in settings)):
        raise ValueError("Use the board take with hand clearance throughout")


def limits(people):
    """Live wrist and finger envelopes. A later mesh pass measures the result."""
    if set(people) != set(CAST):
        raise ValueError("Check all ten arms")
    pts = []
    pads = []
    for name in CAST:
        t = people[name]
        if t.F != N or t.shot != "20" or t.who != name:
            raise ValueError((name, "Wrong performance"))

        def site(bone, end, r):
            pts.append(point(t.world, t.at(bone, end)))
            pads.append(r)

        for hand in (".R", ".L"):
            site("Arm" + hand, 0, 0.112)
            site("Arm" + hand, 1, 0.101)
            site("Wrist" + hand, 0, 0.080)
            site("Wrist" + hand, 1, 0.043)
            for d in range(1, 6):
                for seg, pad in enumerate((0.026, 0.022, 0.019), 1):
                    site(f"Finger.{d}.{seg}" + hand, 0, pad)
                site(f"Finger.{d}.3" + hand, 1, 0.007)
    values = np.stack(pts, axis=1)
    pad = np.broadcast_to(np.asarray(pads)[None, :], values.shape[:2])
    center = values[:, :, (0, 2)]
    shield = values[:, :, 1] + pad
    if not np.isfinite(values).all() or shield.max() > FACE - TOP - CURL:
        raise ValueError(("Recheck the whiteboard depth for these hands", shield.max()))
    return center, pad, shield


def clearance(envelope, tick, xz):
    """For each slip, allow for the whole diagonal, not just the pivot.

    Each frame considers two poses on either side. Extend the exclusion
    zone slightly beyond the card, with a soft return to the free swing.
    """
    if not 1 <= tick <= N:
        raise ValueError("Use a one-based tick")
    section = slice(max(tick - 3, 0), tick + 2)
    xy, r, depth = (a[section] for a in envelope)
    test = depth > HOLD
    at = np.asarray(xz, float)
    if not test.any():
        return np.full(len(at), HOLD)
    distances = np.linalg.norm(at[:, None, :] - xy[test][None, :, :], axis=-1)
    falloff = smooth((distances - r[test] - REACH) / 0.094)
    return HOLD + ((depth[test] - HOLD) * (1 - falloff)).max(1)


def releases(start):
    """Keep each column's original cues. Free lower sheets ahead of upper ones."""
    events = np.asarray(start).reshape(15, 6)
    if not np.isfinite(events).all() or events.min() < 0 or events.max() >= 1:
        raise ValueError("Unexpected release clock")
    return np.sort(events, axis=1)[:, ::-1].ravel()


def track(t, origin, phase, spin, twirl):
    """Open a path to the tray, then let gravity carry the paper through it."""
    x, z = origin
    age = np.maximum(0, t - 0.11)
    fall = np.minimum(2.84 * age, 2.92) * age
    x = x + 0.0025 * smooth(t / 0.15) * np.sin(7.3 * t + phase)
    loose = smooth(t / 0.21)
    bias = spin * (1 - loose) + loose * 0.073 * np.sin(t * (twirl + 8.6) + phase)
    return x, z - fall, bias


def flap(seconds, spin, stagger, stop, start_z):
    """Peel about the upper edge, then ease past the marker tray.

    The top edge must clear the tray by the time the bottom edge can
    reach a pen. The in-plane spin comes after tilt, preserving depth.
    Leave room even for the rolled tip when a wrist is nearby.
    """
    room = FACE - TOP - np.asarray(stop) - CURL
    if (room < 0).any():
        raise ValueError("No room left for the rolled edge")
    t = np.asarray(seconds)
    peel = smooth(t / 0.16)
    wave = np.asarray(spin) * t + stagger
    deadline = 0.11 + np.sqrt((start_z - 0.927) / 2.84)
    tray = smooth(t / deadline)
    leave = np.minimum(room, 0.146 * tray)
    limit = np.minimum((room - leave) / FALL, 0.955)
    tilt = peel * limit * (0.727 + 0.226 * np.cos(wave * 1.87))
    advance = leave + peel * (0.51 + 0.377 * np.sin(wave * 2.13)) * (room - leave - FALL * tilt)
    return FACE - TOP - advance, -np.arcsin(tilt)


# Leave an open drop beside the tray for the rightmost leaves. The
# markers and blue eraser still sit well inside both ends.
TRAY_HALF = 1.20


def ledge(panel):
    (slab,) = [v for v in panel.children if v.name.startswith("Whiteboard | Satin anodized edge")]
    corners = []
    for v in slab.data.vertices:
        x, y, z = v.co
        if (
            abs(abs(x) - 1.8975) < 1e-5
            and abs(abs(y + 0.067) - 0.0715) < 1e-5
            and abs(abs(z + 0.681) - 0.011) < 1e-5
        ):
            corners.append(v)
    if len(corners) != 8:
        raise ValueError("Expected all eight corners of the wide tray")
    for v in corners:
        v.co.x = np.copysign(TRAY_HALF, v.co.x)
    slab.data.update()


def mount(scene, notes, people):
    board = [v for v in scene.objects if v.name.startswith("Ideas on wheels")]
    markers = [v for v in scene.objects if v.name.startswith("Progress bar |")]
    if len(board) != 1 or len(markers) != 2 or len(notes.items) != COUNT:
        raise ValueError("Require the wide whiteboard, bar and 90 notes")
    panel = board[0]
    if abs(panel.location.y - 1.75) > 1e-5:
        raise ValueError("Check the enamel before mounting")
    ledge(panel)
    delta = FACE - BASE
    panel.location.y += delta
    for ob in markers:
        if ob.parent:
            raise ValueError("Unexpected moving magnet")
        ob.location.y += delta + 0.0069
    reach = limits(people)
    leaves = [a[0] for a in notes.items]
    times = releases([a[5] for a in notes.items])
    speeds = np.array([a[7] for a in notes.items])
    bias = np.array([5 * a[6] for a in notes.items])
    angle = np.array([a[4] for a in notes.items])
    pins = np.array([[a[1], a[3]] for a in notes.items]).T

    def release(u):
        tick = 1 + int(round(u * (N - 1)))
        if not 1 <= tick <= N or abs((tick - 1) / (N - 1) - u) > 0.00001:
            raise ValueError("Check the actual shot clock")
        t = np.maximum(0, (u - times) * N / FPS)
        x, z, b = track(t, pins, bias, angle, speeds)
        stop = clearance(reach, tick, np.column_stack([x, z]))
        y, a = flap(t, speeds, bias, stop, pins[1])
        for j, ob in enumerate(leaves):
            ob.location = (float(x[j]), float(y[j]), float(z[j]))
            ob.rotation_euler = (float(a[j]), float(b[j]), 0.0)
            ob.scale = (0.001,) * 3 if z[j] < 0.05 else (1.0,) * 3
        notes.tick = tick

    notes.goto = release
    notes.settings = profile()
    return notes.settings


# Truck along the view axis as the paper falls. Leave the original
# high-five frame (including focus) intact from 82 through the cut.
HOLD_THROUGH = 31
AT_MARK = 82
PULL = 1.28
LOWER = 0.395


def lens(original, tick):
    if not 1 <= tick <= N:
        raise ValueError("Check camera clock")
    if tick >= AT_MARK:
        return original
    eye, aim, focal, aperture, focus = original
    keep = float(smooth((AT_MARK - tick) / (AT_MARK - HOLD_THROUGH)))
    scale = 1.0 / (1.0 - keep * PULL / (1.0 + PULL))
    origin = np.asarray(aim)
    offset = np.asarray(eye, dtype=float) - origin
    offset[2] -= LOWER * keep
    position = tuple(origin + scale * offset)
    return position, aim, focal * scale, aperture, focus


def compose(stage, tick):
    from launch import WALL_LENS
    from location import point_camera

    point_camera(stage.cam, *lens(WALL_LENS, tick))
