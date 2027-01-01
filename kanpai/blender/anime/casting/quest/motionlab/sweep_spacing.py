"""Choreograph the arms beside the speaking or striking performer.

These offsets are part of the action, upstream of skinning and cloth.
No collision response is applied to the photographed image.
"""

import numpy as np
from bones import side
from joints import T, around, bell, mul, smooth, zr

SEATS = {"Junior": -0.115, "Senior": 0.090}
REVERSE = 0.892
BOARD = "pass before the high five v1"
REVISED = {"10", "20"}


def seat(t):
    if t.shot == "10" and t.who in SEATS:
        if not t.seated or t.props:
            raise ValueError("Only the seated guests can move before applauding")
        t.world = t.world.copy()
        t.world[:, 0, 3] += SEATS[t.who]
        t.cake_place = SEATS[t.who]
        t.cake_lens = reverse


def reverse(tick):
    # Keep the macro track and focus pull. Open up only after the cut.
    return 1.0 if tick <= 61 else REVERSE


def pass_by(t, tag, sh, e, w):
    """Bring the elbow in, then let the free forearm follow the body turn."""
    if (t.shot, t.who, tag) != ("20", "Senior", ".L"):
        return None
    if tag in t.props or side(t.sign) == tag:
        raise ValueError("Only the free arm can cross the board")
    f = np.arange(1, t.F + 1)
    carry = 1.0 - smooth((f - 55) / 13.0)
    arc = bell(f - 62, 7.0) * smooth((f - 46) / 9.0) * (1.0 - smooth((f - 70) / 8.0))
    # Rotate on the original shoulder-to-wrist chord. Neither the lengths
    # nor the hand's world target changes while the fingers are at the board.
    e = sh + mul(around(w - sh, np.deg2rad(-14.0 * carry)), e - sh)
    # The palm leaves the wall before swinging. Reorient wrist and all finger
    # joints together. Finish well before the other hand contacts its partner.
    basis = t.world[:, :3, :3]
    turn = T(basis) @ zr(np.deg2rad(-26.0 * arc)) @ basis
    t.pass_free = BOARD
    return e, e + mul(turn, w - e), turn


def settings(shot):
    if shot == "10":
        return {"seat_x_m": dict(SEATS), "reverse_lens": REVERSE, "right_tuck_layers": 2}
    if shot == "20":
        from sweep_shirt import BOARD_MM

        return {"free_arm": BOARD, "underarm_mm": BOARD_MM}
    raise ValueError(shot)


def check_cast(shot, actors):
    if shot == "10":
        if getattr(actors["Senior"], "clap_layers", 0) != 2:
            raise ValueError("Check both layers under the right lapel")
        for who, x in SEATS.items():
            t = actors[who].take
            if getattr(t, "cake_place", None) != x or getattr(t, "cake_lens", None) is not reverse:
                raise ValueError((shot, who, "Missing seat or lens correction"))
    if shot == "20":
        a = actors["Senior"]
        if getattr(a.take, "pass_free", None) != BOARD or getattr(a, "board_tuck", 0) != 2:
            raise ValueError((shot, "Check the non-striking arm and both shirt layers"))
    return settings(shot)


def check_seam(hits):
    """A clean count in empty space is not evidence of a closed seam."""
    if (
        sum(hits.values()) != 609
        or not all(type(n) == int and n > 0 for n in hits.values())
        or any("Shirt front" in k for k in hits)
        or hits.get("Set sleeve.L | Senior", 0) < 100
        or hits.get("Coat forepart.L | Senior", 0) < 100
        or not any(k.startswith(("Sleeve insertion.L", "Sleeve seam.L")) for k in hits)
    ):
        raise ValueError("Check the left armhole at frame 186")


def require_settings(shot, configs):
    if shot in REVISED and (
        not configs or any(cfg.get("spacing") != settings(shot) for cfg in configs)
    ):
        raise ValueError((shot, "Retake uses earlier neighbour spacing"))
