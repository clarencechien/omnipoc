"""Tailor the three working suit sleeves in the reverse close-ups.

The cloth is cut in drawing coordinates before simulation. The measurements
are in mm on the evaluated surfaces. Use separate sets for the white shirt
and the jacket that goes over it. The gripping wrist and glass are fixed.
"""

from functools import lru_cache
import json
from pathlib import Path
import numpy as np
from joints import smooth

SIDES = {"Lead": ".R", "Junior": ".L", "Senior": ".R"}
RECORD = Path(__file__).with_name("kanpai-sweep-patterns.json")
REVISION = "barrel and jacket v1"
POSES = {"12": ("point_up", 89), "13": ("at_mouth", 86), "24": ("mirror", 93), "28b": ("watch", 69)}


def active(shot, who):
    return (shot in ("11", "28a") and who in SIDES) or (shot in POSES and who == "Lead")


def side(shot, who):
    if shot == "24" and who == "Lead":
        return ".L"
    return SIDES[who]


def version(shot):
    return "cotton rib v1" if shot == "24" else REVISION


def rib_draft(record):
    """The unbuttoned cotton return can sit closer than a lined jacket."""
    from sweep_wrist import trim, periodic

    if (record["shot"], record["side"]) != ("24", ".L"):
        raise ValueError("Expected the mirror-side cotton cuff")
    gaps = np.asarray([record["coat_to_shirt_mm"], record["coat_to_arm_mm"]], dtype=float)
    if gaps.shape != (2, 17) or not np.isfinite(gaps).all() or gaps.min() < 0:
        raise ValueError("Missing rib stations")
    room = np.minimum(gaps[0] - 2.4, gaps[1] - 5.0)
    return trim(record["shirt_mm"]), periodic(np.clip(0.94 * room, 0.0, 12.0))


@lru_cache(maxsize=1)
def cotton_band():
    return rib_draft(json.loads(RECORD.with_name("kanpai-sweep-cotton.json").read_text()))


def sectors(rows):
    """The facing and shirt are cut from the same 68-column pattern."""
    values = np.array(rows)
    if (
        values.ndim != 2
        or not values.shape[0]
        or values.shape[1] != 68
        or not np.isfinite(values).all()
        or values.min() < 0
    ):
        raise ValueError("Expected non-negative jacket clearances at every column")
    return np.roll(values, 2, axis=-1).reshape(-1, 17, 4).min((0, 2))


def calibrate(before, fitted):
    from sweep_wrist import measure_sectors

    cuts = {}
    for who, tag in SIDES.items():
        raw = before[who]
        cloth = fitted[who]
        if any(s["who"] != who for s in (*raw, cloth)):
            raise ValueError("Mismatched sleeves")
        needs = ["11", "28a"] if who == "Lead" else ["28a"]
        if [x["shot"] for x in raw] != needs or cloth["shot"] != needs[0]:
            raise ValueError("Incomplete fittings")
        grid = measure_sectors([r["d"] for take in raw for r in take["readings"]])
        jacket = {
            key: sectors([r[key] for r in cloth["readings"]]).round(3).tolist()
            for key in ("lip", "under")
        }
        cuts[who] = dict(
            side=tag,
            shirt_poses={s["shot"]: [r["tick"] for r in s["readings"]] for s in raw},
            shirt_mm=grid.tolist(),
            jacket_poses={cloth["shot"]: [r["tick"] for r in cloth["readings"]]},
            coat_to_shirt_mm=jacket["lip"],
            coat_to_arm_mm=jacket["under"],
        )
    return cuts


def draft(who, record):
    from sweep_wrist import trim, periodic

    if record["side"] != SIDES[who]:
        raise ValueError("Use the working arm")
    shirt = trim(record["shirt_mm"])
    gaps = np.asarray([record["coat_to_shirt_mm"], record["coat_to_arm_mm"]], dtype=float)
    if gaps.shape != (2, 17) or not np.isfinite(gaps).all() or gaps.min() < 0:
        raise ValueError("Missing jacket stations")
    room = np.minimum(gaps[0] - 3.6, gaps[1] - 9.3)
    # Only remove excess cloth where the turned seam clears both layers.
    coat = periodic(np.clip(0.86 * room, 0.0, 9.2))
    return shirt, coat


@lru_cache(maxsize=3)
def pattern(who):
    return draft(who, json.loads(RECORD.read_text())[who])


def close_coat(q, axes, coat):
    """Ease towards the elbow over 117 mm, preserving each hem height."""
    if (
        q.shape != (81, 68, 3)
        or coat.shape != (68,)
        or not np.isfinite(q).all()
        or not np.isfinite(coat).all()
        or np.any(coat < 0)
    ):
        raise ValueError("Expected a complete jacket sleeve and trim profile")
    radial = q - q.mean(axis=1, keepdims=True)
    radial[:, :, 2] = 0
    depth = q[-1, :, 2].mean() - q[:, :, 2].mean(1)
    spread = smooth(1.0 - depth * abs(axes[2]) * 1000 / 117.0)
    radius = np.linalg.norm(radial * np.abs(axes), axis=2) * 1000.0
    factor = spread[:, None] * coat[None, :]
    if np.any((factor > 0) & (radius < factor + 10)):
        raise ValueError("Excessive jacket trim")
    return -radial * (factor / np.maximum(radius, 1.0))[:, :, None]


def medallion_delta(c, base, delta):
    """Carry the button line with the turned sleeve, including its holes."""
    v = base[:, :, 2].mean(1)
    i = np.interp(c[2], v, np.arange(len(v)))
    index = np.argmin(np.linalg.norm(c - base[round(i)], axis=1))
    return np.array([np.interp(i, np.arange(len(v)), x) for x in delta[:, index, :].T])


def office(shot, who):
    return who == "Lead" and shot in ("07", "17")


def tailor_panel(a, label, q):
    import sweep_pair_cuffs as pairs

    import sweep_listener

    if a.who in sweep_listener.ACTORS.get(a.shot, ()):
        return pairs.panel(a, label, q, stock="26")
    if a.who in pairs.CAST.get(a.shot, ()):
        import sweep_sleeve

        if a.shot == "21" and sweep_sleeve.first_fitting:
            return
        return pairs.panel(a, label, q)
    if office(a.shot, a.who) and label == "Set sleeve.R":
        from sweep_office import REVISION as office_pass, CLEARANCE, trim

        delta = close_coat(q, a.axes, trim(CLEARANCE[a.shot]))
        a.jacket_offset = q.copy(), delta
        q[:] += delta
        a.working_jacket = office_pass
    if not active(a.shot, a.who):
        return
    tag = side(a.shot, a.who)
    band, outer = cotton_band() if a.shot == "24" else pattern(a.who)
    if label == "Set sleeve" + tag:
        delta = close_coat(q, a.axes, outer)
        a.jacket_offset = q.copy(), delta
        q[:] += delta
    if label == "Barrel cuff" + tag:
        from sweep_wrist import take_in

        q[:] = take_in(q, a.axes, band)
        a.clink_barrel = version(a.shot)


def move_button(a, label, center):
    if label == "Kissing button" and hasattr(a, "sleeve_deltas"):
        pos = np.asarray(center)
        tag = ".L" if center[0] > 0 else ".R"
        return pos + medallion_delta(pos, *a.sleeve_deltas[tag])
    if (
        label == "Kissing button"
        and (active(a.shot, a.who) or office(a.shot, a.who))
        and (center[0] > 0) == (side(a.shot, a.who) == ".L")
    ):
        pos = np.asarray(center)
        return pos + medallion_delta(pos, *a.jacket_offset)
    return center


def needed(shot):
    """First visible arc at the bottom of 11, then a cut away at 33."""
    from score import LENGTH

    if shot == "11":
        return range(23, 33)
    if shot == "28a":
        return range(1, LENGTH[shot] + 1)
    raise ValueError("Select a clink")


def confirm(actors, shot):
    for who in SIDES:
        if active(shot, who):
            actor = actors[who]
            if getattr(actor, "clink_barrel", None) != version(shot) or not hasattr(
                actor, "jacket_offset"
            ):
                raise ValueError((shot, who, "Missing sleeve and jacket fitting"))


def require_trials(report):
    """The three reconstructed wrists must be clear independently of camera coverage."""
    count = 0
    if report["revision"] != REVISION or set(report["shots"]) != {"11", "28a"}:
        raise ValueError("Remeasure both sleeve patterns")
    for k, (first, last) in {"11": (23, 73), "28a": (1, 117)}.items():
        cast = report["shots"][k]
        if set(cast) != set(SIDES):
            raise ValueError((k, "Check all three suit cuffs"))
        for who, side in SIDES.items():
            item = cast[who]
            if (
                item["ticks"] != [first, last]
                or item["checked"] != last - first + 1
                or item["arm"] != side
                or item["upper_contact_ticks"] != []
                or item["closest_upper_contact_mm"] is not None
            ):
                raise ValueError((k, who, "Recheck the working arm under the sleeve"))
            for tag in ("shirt_mm", "edge_mm", "jacket_to_shirt_mm", "jacket_to_arm_mm"):
                verify_range(item[tag])
            count += item["checked"]
    compare = report["comparison"]
    if (compare["shot"], compare["who"], compare["tick"]) != ("11", "Lead", 29):
        raise ValueError("Expected the original cuff insert")
    tests = compare["fittings"]
    for stage in ("stock", "shirt", "both"):
        for label in ("shirt_mm", "jacket_to_shirt_mm", "jacket_to_arm_mm"):
            verify_range(tests[stage][label])
    for label in ("shirt_mm", "jacket_to_shirt_mm"):
        if tests["both"][label][2] >= tests["stock"][label][2]:
            raise ValueError("Either the sleeve or its facing still needs fitting")
    return count


def verify_range(row):
    bounds = np.asarray(row, dtype=float)
    if (
        bounds.shape != (3,)
        or not np.isfinite(bounds).all()
        or bounds[0] <= 0
        or (np.diff(bounds) < 0).any()
    ):
        raise ValueError("Missing sleeve distances")


def check_sleeve(shot, report):
    """The hem can look closed with an open, intersecting shirt inside it."""
    from score import LENGTH

    if (report["shot"], report["who"], report["side"], report["pattern"]) != (
        shot,
        "Lead",
        side(shot, "Lead"),
        version(shot),
    ):
        raise ValueError("Wrong working sleeve")
    name, tick = POSES[shot]
    for part, lo, hi in (("", 1, LENGTH[shot]), (name, tick, tick)):
        rows = [report[s][part] if part else report[s] for s in ("stock", "both")]
        for r in rows:
            if r["ticks"] != [lo, hi] or r["checked"] != hi - lo + 1:
                raise ValueError("Missing poses of the working arm")
            if r["upper_contact_ticks"] or r["closest_upper_contact_mm"] is not None:
                raise ValueError("Recheck arm and shirt surfaces")
            for key in ("edge_mm", "shirt_mm", "jacket_to_shirt_mm", "jacket_to_arm_mm"):
                verify_range(r[key])
        for key in ("edge_mm", "shirt_mm", "jacket_to_shirt_mm"):
            if rows[1][key][2] >= rows[0][key][2]:
                raise ValueError("Fit the wrist and jacket together")


def require_sleeve(shot, take, report):
    from score import LENGTH

    if take.get("barrel_ticks") != list(range(1, LENGTH[shot] + 1)) or {
        r.get("clink_barrel") for r in take["settings"]
    } != {version(shot)}:
        raise ValueError((shot, "A prior wrist is still in the picture"))
    check_sleeve(shot, report)


def require_watch(takes, report):
    from score import LENGTH

    keys = ("12", "28b")
    if set(report) != set(keys):
        raise ValueError("Check the two watch gestures")
    for k in keys:
        require_sleeve(k, takes[k], report[k])
    return (
        f"第 12、28b 鏡的 {sum(LENGTH[k] for k in keys)} 格另外核對了主角[指向上方與手錶的右袖](kanpai-sweep-point.json)。"
        "戴錶的左手另查錶帶與捲袖的位置。"
    )


def require_mirror(take, report):
    require_sleeve("24", take, report)
    before, after = (report[s]["mirror"]["edge_mm"][2] for s in ("stock", "both"))
    return (
        f"第 24 鏡的棉衫另量[左袖口和手腕](kanpai-sweep-mirror.json)。第 93 格手心轉向鏡子時，"
        f"內圈到手腕的最大取樣間距從 {before:.3f} 降至 {after:.3f} 毫米。"
    )


def require_sip(take, report):
    from score import LENGTH

    require_sleeve("13", take, report)
    before, after = (report[key]["at_mouth"]["edge_mm"][2] for key in ("stock", "both"))
    return (
        f"第 13 鏡主角從拿杯到轉頭的 {LENGTH['13']} 格沿用碰杯時的右袖。"
        f"第 86 格白袖口邊緣到手臂的最大取樣間距從 {before:.3f} 降至 {after:.3f} 毫米。"
        "見[喝酒時的右袖試穿紀錄](kanpai-sweep-sip.json)。"
    )


def require(takes, report=None):
    from score import LENGTH

    for k in ("11", "28a"):
        take = takes[k]
        covered = take.get("barrel_ticks", [])
        if (
            sorted(set(covered)) != covered
            or not set(needed(k)).issubset(covered)
            or not set(covered).issubset(range(1, LENGTH[k] + 1))
        ):
            raise ValueError((k, "Missing photographed cuff"))
        if {r["clink_barrel"] for r in take["settings"] if r.get("clink_barrel")} != {REVISION}:
            raise ValueError((k, "Recheck the working sleeve"))
    text = (
        f"第 11 鏡有 {len(takes['11']['barrel_ticks'])} 格、第 28a 鏡有 {len(takes['28a']['barrel_ticks'])} 格採用重裁的白襯衫與外套袖口。"
        "其中包括第 11 鏡第 23 至 32 格的主角舉杯近景。"
    )
    if report is not None:
        count = require_trials(report)
        text += f"另查[三人握杯試穿紀錄](kanpai-sweep-barrel.json)的 {count} 個姿勢，分開量皮膚、襯衫和外套。"
    return text
