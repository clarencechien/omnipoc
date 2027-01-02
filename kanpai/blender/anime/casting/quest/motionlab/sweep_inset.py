"""Place the inner armhole before projecting the cloth onto the arm.

A nearest-surface projection can push two adjacent vertices out through
opposite sides of a limb. Bring the seam towards the ribs first. Apply
the same displacement to the sleeve, body, facings and insertion thread.
All offsets are in the character's rest frame in metres.
"""

import numpy as np
from joints import smooth
from bones import side

# Right and left allowances. A smaller positive x is inboard on the left.
SEATED_REST = ("09", "12", "13", "28b", "28c")
ALLOWANCE = {
    **{(shot, "Senior"): (0.088, 0.0) for shot in SEATED_REST},
    **{(shot, "Junior"): (0.0, 0.048) for shot in SEATED_REST if shot != "09"},
    ("05", "Host"): (0.058, 0.0),
    ("10", "Host"): (0.086, 0.086),
    ("10", "Junior"): (0.023, 0.023),
    ("09", "Junior"): (0.023, 0.023),
    ("27", "Lead"): (0.024, 0.024),
    ("27", "Junior"): (0.023, 0.023),
    ("26", "Lead"): (0.024, 0.024),
    ("26", "Junior"): (0.021, 0.021),
    ("29a", "Junior"): (0.039, 0.022),
    ("15", "Senior"): (0.052, 0.052),
    ("19", "Senior"): (0.052, 0.052),
    ("20", "Junior"): (0.048, 0.024),
    # At the new board marks the right elbow clears the chest. Taking
    # the old 89 mm here would uncover the shirt along the jacket side.
    ("20", "Senior"): (0.014, 0.045),
    ("10", "Senior"): (0.062, 0.054),
    ("26", "Senior"): (0.048, 0.043),
    ("27", "Senior"): (0.052, 0.043),
    ("11", "Junior"): (0.0, 0.068),
    ("28a", "Junior"): (0.0, 0.068),
    ("11", "Senior"): (0.088, 0.0),
    ("28a", "Senior"): (0.088, 0.0),
}


def armpit(base, center, sign, extent, width, span):
    relative = base - center
    # Keep the exterior of the deltoid and the two sides of the placket fixed.
    inside = smooth((width - sign * relative[:, 0]) / width)
    side_panel = smooth((sign * base[:, 0] / span - 0.34) / 0.37)
    return np.exp(-np.sum((relative / extent) ** 2, axis=1)) * inside * side_panel


def shirt(base, head, sign, span):
    x, y, z = ((base - head) / span).T
    return (
        smooth((sign * x + 0.58) / 0.53)
        * smooth((1.03 - abs(y)) / 0.60)
        * smooth((z + 1.37) / 0.76)
        * smooth((0.13 - z) / 0.29)
    )


def sleeve_names(parts):
    result = {}
    for panel in parts:
        if not panel.sleeve:
            continue
        tag = panel.name[-2:]
        if tag not in (".L", ".R") or tag in result:
            raise ValueError(("Ambiguous sleeve", panel.name))
        result[tag] = panel.name
    if len(result) != 2:
        raise ValueError(("Incomplete sleeves", result))
    return result


def fit(a):
    import sweep_axis

    part = sweep_axis.pattern(a)
    if part:
        a.axis_inset = values = part.allowance()
    else:
        values = ALLOWANCE.get((a.take.shot, a.who))
    if values is None:
        return {}
    from blocks import panels

    # The innkeeper's sleeve is cut from his jinbei, not a suit block.
    # Propagate the inset to the sleeve that is actually sewn to this side.
    sleeves = sleeve_names(panels(a))
    span = a.block.shoulder[0] * a.block.unit
    senior = a.who == "Senior"
    extent = (0.147, 0.106, 0.093) if senior else (0.115, 0.072, 0.058)
    width = 0.052 if senior else 0.032
    if not senior and a.take.shot in ("26", "29a"):
        extent, width = (0.113, 0.079, 0.070), 0.020
    limits = {}
    angle = 1.16
    if a.who == "Host" and a.take.shot in ("05", "10"):
        # Let the inside fold of the wide indigo sleeve sit behind the
        # raised arm, leaving the grip and the cuff free to rotate.
        angle, extent, width = 0.38, (0.115, 0.114, 0.093), 0.072
        limits[".L"] = (0.006, 0.027)
    elif senior and (a.take.shot in ("15", "19") or a.take.shot in SEATED_REST):
        # Typing brings both elbows forward. At the pub the right arm
        # turns under the armhole. Keep the left pattern in place.
        angle, extent, width = 0.55, (0.147, 0.114, 0.093), 0.074
        if a.take.shot in SEATED_REST:
            # Resting on the left pads brings the inner upper arm under
            # the jacket. Allow the same outer clearance as the birthday
            # fitting, including the return from the table edge.
            limits[".L"] = (0.010, 0.036)
    elif a.take.shot in ("11", "28a") or (not senior and a.take.shot in SEATED_REST[1:]):
        # The glasses meet across the table. The fold now starts at a
        # different notch around the seam from a two-handed clap.
        if senior:
            angle, extent, width = 0.55, (0.147, 0.114, 0.093), 0.074
        else:
            angle, extent, width = 0.38, (0.115, 0.085, 0.078), 0.068
            limits[".R"] = (0.006, 0.026)
    for sign, amount in zip((-1, 1), values, strict=True):
        if not amount:
            continue
        tag = side(sign)
        head = a.take.rest["Arm" + tag][0]
        name, path, theta, _ = a.inset[sign]
        # The striking arm rises across the chest. Move the notch around
        # this armhole without displacing the resting side of the jacket.
        seam_angle, seam_extent, seam_width = angle, extent, width
        if a.take.shot == "20" and tag == ".R":
            if senior:
                seam_angle, seam_extent, seam_width = 0.38, (0.147, 0.124, 0.104), 0.085
            else:
                seam_angle, seam_extent, seam_width = 0.80, (0.115, 0.085, 0.078), 0.039
        center = a.xyz(path[np.argmin(abs(theta + seam_angle))])
        for ob in a.rig.children:
            if ob.type != "MESH" or ob.hide_render:
                continue
            label = ob.name.removeprefix("Lining | ")
            under = label.startswith("Shirt front")
            if not (under or label.startswith((name, sleeves[tag], "Sleeve insertion" + tag))):
                continue
            base = np.empty((len(ob.data.vertices), 3), "f")
            ob.data.vertices.foreach_get("co", base.ravel())
            if under:
                change = 0.030 * shirt(base, head, sign, span)
                if (
                    senior
                    and a.take.shot == "20"
                    and tag == ".L"
                    and label.startswith("Shirt front.L")
                    and not getattr(a.take, "before_board_tuck", False)
                ):
                    from sweep_shirt import board_tuck

                    extra = board_tuck(base, a.take.rest["Chest"][0])
                    if not np.any(extra > 0.0):
                        raise ValueError("Check the shirt block at the board")
                    change = change + extra
                    a.board_tuck = getattr(a, "board_tuck", 0) + 1
            else:
                change = amount * armpit(base, center, sign, seam_extent, seam_width, span)
            if not np.any(change > 0.000001):
                continue
            if not ob.data.shape_keys:
                ob.shape_key_add(name="Basis", from_mix=False)
            key = ob.shape_key_add(name="Armhole | ease" + tag, from_mix=False)
            base[:, 0] -= sign * change
            key.data.foreach_set("co", base.ravel())
            key.value = 1.0
        limits[tag] = (0.006, 0.026)
    return limits
