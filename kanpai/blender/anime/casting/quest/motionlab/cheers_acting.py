"""28d | Eyelines, cheek follow-through and separate listening beats."""

import numpy as np

from joints import bell, smooth, xr, yr, zr

# Turn toward partner, counter-tilt, anticipation, laugh nod, second blink.
# Signs here are in actor space (+X is the actor's left).
REACTION = {
    "Bob": (9.5, -5.4, 8, 3.7, 109),
    "Junior": (-12.0, -3.8, 4, 4.8, 92),
    "Pony": (14.5, 6.7, 6, 4.4, 119),
    "Host": (-8.4, 4.6, 11, 6.3, 128),
    "Lead": (11.2, -2.5, 5, 3.3, 105),
    "Senior": (-10.0, 3.4, 10, 2.9, 89),
}


def beat(t, hi, answer):
    f = t.t * 25 + 1
    turn, roll, offset, nod, blink = REACTION[t.who]
    # Eyes lead the head. Shorter, smaller shifts come before the second
    # shoulder response. Keep the eyes on their mark as the head catches up.
    meet = hi - offset - 10
    catch = answer + 3
    first = smooth((f - meet + 6) / 11) * smooth((hi + 9 - f) / 16)
    again = smooth((f - catch + 10) / 18) * smooth((catch + 25 - f) / 20)
    look = smooth((f - meet + 7) / 3.8) * smooth((hi + 2 - f) / 5.3) + 0.89 * smooth(
        (f - catch + 10) / 4.6
    ) * smooth((catch + 16 - f) / 6.8)
    return f, turn, roll, nod, blink, meet, first, again, look


def listen(t, hi, answer):
    f, turn, roll, nod, _, _, first, again, _ = beat(t, hi, answer)
    onset = bell(f - hi + 6, 7.4)
    catch = bell(f - hi - 5, 7.0)
    dip = bell(f - answer - 5, 6.3)
    laugh = bell(f - hi - 14, 6.9)
    t.exchange = turn * (0.83 * first + 0.96 * again)
    tilt = roll * (0.77 * first - 0.37 * onset + 0.66 * catch + again - 0.52 * dip)
    pitch = nod * (0.72 * onset - 0.91 * catch + 0.46 * laugh + 0.66 * dip - 0.54 * again)
    for key, gain in (("Neck", 0.44), ("Skull", 1.0)):
        r = np.deg2rad(gain)
        # Pitch about the moving character's own right-left axis.
        t.place(key, zr(r * t.exchange) @ t.R[key] @ xr(r * pitch) @ yr(r * tilt))


def expression(t, hi, answer):
    c = t.controls
    f, turn, _, _, blink, meet, first, again, look = beat(t, hi, answer)
    s = np.sign(turn)
    girl = t.who in ("Pony", "Bob")
    smile = bell(f - hi + 4, 11.8)
    answer_smile = bell(f - answer - 2, 12.1)
    hold = bell(f - meet + 4, 10.3)
    listen = bell(f - blink - 6, 10.6)
    laugh = bell(f - hi - 4, 8.2)
    # A short glance at a neighbour (or back at the cup), followed by
    # vestibular compensation. The gaze driver spans .35 rad per unit.
    c["look_x"] = np.clip(
        0.87 * c["look_x"]
        + np.deg2rad(1.43 * turn * look - 0.8 * t.exchange) / 0.35
        - 0.121 * s * bell(f - blink - 5, 7.9),
        -0.81,
        0.81,
    )
    c["look_up"] = np.clip(
        0.76 * c["look_up"]
        + 0.055 * first
        + 0.081 * again
        - 0.16 * listen
        + 0.037 * bell(f - hi - 11, 5.5),
        -0.65,
        0.65,
    )
    if t.who == "Lead":
        # Keep the pupil inside the opening of the near spectacle lens.
        c["look_x"] *= 0.8
        c["look_up"] *= 0.78
    # Give the short-haired guest a quieter pre-smile, the host a larger
    # exhale. Keep the song's bilabial closures exactly at their own ticks.
    intensity = dict(Bob=0.86, Pony=0.94, Junior=0.68, Host=1.0, Lead=0.76, Senior=0.60)[t.who]
    c["smile"] = np.clip(
        c["smile"] * (0.90 - 0.28 * hold - 0.29 * listen)
        + 0.14 * smile
        + 0.12 * answer_smile
        + 0.12 * laugh,
        0.02,
        1,
    )
    c["jaw"] *= (
        1
        - (0.29 - 0.18 * intensity) * hold
        - 0.21 * listen
        - (0.23 if girl else 0.16) * (1 - intensity * 0.55) * laugh
    )
    # The bobbed guest catches herself smiling. One corner pulls first,
    # she watches the exchange, then shuts her eyes for a short chuckle.
    # The ponytailed guest has already broken into a much longer laugh.
    short = t.who == "Bob"
    moment = f - hi
    if short:
        hold_back = bell(moment + 0.9, 10.8)
        c["jaw"] *= 1 - 0.41 * hold_back + 0.082 * bell(moment - 9.1, 4.1)
        c["smile"] *= 1 - 0.178 * hold_back + 0.034 * bell(moment - 12.5, 5.2)
        c["smile"] = np.clip(c["smile"], 0.02, 1.0)
        c["look_x"] += 0.164 * bell(moment - 3, 4.6)
    c["press"] = 1 - smooth((c["jaw"] - 0.005) / 0.054)
    c["wide"] *= 0.84 + 0.11 * smile
    c["asym"] = np.clip(
        0.81 * c["asym"] + s * (0.24 * first - 0.16 * laugh + 0.19 * again), -0.55, 0.55
    )
    if short:
        c["asym"] = np.clip(
            c["asym"] + 0.226 * bell(moment + 4.8, 6.9) - 0.077 * laugh, -0.55, 0.55
        )
    # Eyelids and left/right cheek pads follow different curves. Preserve
    # the closed-lid keys during the laugh. Keep a quiet blink on recovery.
    for side, d in (("l", 1), ("r", -1)):
        lead = s * d
        x = f - blink + 0.21 * lead
        bl = smooth((x + 2.85) / 2.4) * smooth((4.42 - x) / 3.54)
        eye = "close_" + side
        if short:
            v = moment + 0.32 * lead
            weight = smooth((v + 8) / 5.5) * smooth((22 - v) / 6.5)
            chuckle = smooth((v - 3.47) / 3.12) * smooth((13.64 - v) / 4.72)
            relaxed = np.maximum(0.14 * c[eye], chuckle)
            c[eye] = (1 - weight) * c[eye] + weight * relaxed
        c[eye] = np.maximum(c[eye], bl)
        cheek = "apple_" + side
        after = np.interp(f - 1.42 + 0.87 * lead, f, c["smile"])
        c[cheek] = np.clip(
            0.72 * c[cheek] + 0.32 * after + 0.058 * lead * (first - 0.69 * again) + 0.074 * laugh,
            0,
            1,
        )
        sq = "squeeze_" + side
        c[sq] = np.clip(0.83 * c[sq] + 0.22 * c[cheek] + 0.095 * after + 0.05 * bl, 0, 1)
        inner, outer = "inner_" + side, "outer_" + side
        lift = bell(f - meet + 4.4 + lead, 5.5)
        c[inner] = np.clip(
            c[inner] * 0.72 + 0.096 * lift + 0.065 * listen - 0.04 * laugh, -0.5, 0.84
        )
        if t.who in ("Host", "Lead"):
            # Relax the inner end of the dark brow as the eyes turn.
            amount = 0.33 if t.who == "Host" else 0.19
            c[inner] = np.clip(c[inner] + amount * (0.59 + 0.41 * smile), -0.5, 0.85)
        c[outer] = np.clip(
            0.81 * c[outer]
            + (0.16 + 0.101 * lead) * lift
            + (0.14 - 0.08 * lead) * again
            - 0.05 * laugh,
            -0.4,
            1,
        )
    c["blink"] = (c["close_l"] + c["close_r"]) * 0.5
    c["cheek"] = np.clip(0.85 * (c["apple_l"] + c["apple_r"]) * 0.5 + 0.15 * c["cheek"], 0, 1)
    c["brows"] = 0.68 * c["brows"] + 0.068 * (c["outer_l"] + c["outer_r"]) - 0.033 * c["cheek"]
    if not all(np.isfinite(x).all() for x in c.values()):
        raise ValueError("Invalid expression for " + t.who)
