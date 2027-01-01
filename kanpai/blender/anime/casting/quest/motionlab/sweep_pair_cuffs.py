"""Fit both sleeves from independent measurements throughout a complete gesture.

Rebuild a pattern in Blender using WORK SHOT OUT --redraft or check the final
pair with WORK SHOT OUT --scans DIR. The clink in 11/28a has its own fit.
"""

from functools import lru_cache
from pathlib import Path
from unittest.mock import patch
import json, sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_wrist import measure_sectors, periodic, trim, take_in

CAST = {
    "04": ("Lead",),
    "15": ("Lead", "Senior"),
    "21": ("Lead", "Junior", "Senior"),
    "25": ("Lead",),
    "26": ("Lead", "Junior", "Senior"),
    "27": ("Lead", "Junior", "Senior"),
    "29a": ("Lead", "Junior"),
}
TRIAL = {
    "04": (1, 5, 9, 13, 16, 19, 23, 26, 30, 35, 41, 48, 54, 58, 61, 68, 73, 82, 93, 106, 117),
    "15": (
        1,
        6,
        12,
        18,
        24,
        26,
        31,
        35,
        38,
        43,
        46,
        49,
        52,
        54,
        56,
        58,
        60,
        63,
        64,
        66,
        68,
        70,
        73,
        80,
        88,
        93,
        100,
        112,
        116,
    ),
    "21": (
        1,
        8,
        15,
        24,
        35,
        41,
        47,
        52,
        54,
        60,
        67,
        74,
        83,
        91,
        97,
        98,
        106,
        113,
        120,
        124,
        129,
        137,
        142,
        143,
        151,
        159,
        177,
        185,
        196,
        212,
        225,
    ),
    "25": (
        1,
        4,
        7,
        10,
        13,
        16,
        19,
        22,
        26,
        29,
        31,
        35,
        42,
        51,
        62,
        70,
        78,
        83,
        88,
        91,
        95,
        99,
        103,
        106,
        109,
        112,
        116,
    ),
    "26": (
        1,
        15,
        27,
        41,
        57,
        68,
        99,
        113,
        129,
        145,
        162,
        172,
        183,
        186,
        189,
        192,
        195,
        198,
        201,
        207,
        213,
        219,
        225,
        233,
    ),
    "27": (
        1,
        11,
        22,
        37,
        41,
        62,
        78,
        101,
        109,
        117,
        123,
        129,
        134,
        141,
        151,
        161,
        174,
        183,
        196,
        212,
        223,
        240,
        247,
        256,
        264,
        272,
        281,
        290,
    ),
    "29a": (
        1,
        8,
        16,
        30,
        43,
        57,
        62,
        68,
        77,
        80,
        84,
        89,
        96,
        100,
        108,
        112,
        124,
        133,
        146,
        154,
        159,
        165,
        170,
        174,
    ),
}
TAGS = (".R", ".L")
REVISION = "two working cuffs v1"


def wears_watch(shot):
    """Senior also plays the doctor, who wears a lab coat without a watch."""
    return shot != "15"


def has_watch(shot):
    return wears_watch(shot) and "Senior" in CAST.get(shot, ())


def pattern_path(shot):
    return Path(__file__).with_name(f"kanpai-sweep-bands-{shot}.json")


def calibrate(shot, raw, dressed):
    from sweep_barrel import sectors

    result = {}
    for who in CAST[shot]:
        pair = {}
        for tag in TAGS:
            stock = raw[who][tag]
            shirt = dressed[who][tag]
            for rows in (stock, shirt):
                if tuple(r["tick"] for r in rows) != TRIAL[shot]:
                    raise ValueError("Missing points in the arm arc")
            ring = measure_sectors([r["d"] for r in stock])
            lip, skin = (sectors([r[k] for r in shirt]).round(3) for k in ("lip", "under"))
            pair[tag] = dict(
                shirt_mm=ring.tolist(),
                coat_to_shirt_mm=lip.tolist(),
                coat_to_arm_mm=skin.tolist(),
                initial_max_mm=[
                    round(float(np.max([r["d"][-1] for r in stock])), 3),
                    round(float(np.max([r["lip"] for r in stock])), 3),
                ],
            )
        result[who] = pair
    return dict(shot=shot, revision=REVISION, poses=list(TRIAL[shot]), people=result)


def bare_wrist(shot, who, tag):
    # The standard left sleeve is drafted to clear Senior's watch case.
    # The doctor has the same wrist, but the extra fabric now hangs loose.
    return who == "Senior" and not wears_watch(shot) and tag == ".L"


def shirt_cut(sectors, bare):
    return trim(sectors, limit=14.8 if bare else 9.3)


def draft(record, *, bare=False):
    allowance = np.asarray([record["coat_to_shirt_mm"], record["coat_to_arm_mm"]], float)
    if allowance.shape != (2, 17) or not np.isfinite(allowance).all() or allowance.min() < 0:
        raise ValueError("Invalid jacket seam")
    # Leave room for the folded edge and a second layer inside the sleeve.
    room = np.minimum(allowance[0] - 3.4, allowance[1] - 7.4)
    return shirt_cut(record["shirt_mm"], bare), periodic(
        np.clip(0.89 * room, 0, 13.4 if bare else 9.6)
    )


@lru_cache(maxsize=4)
def patterns(shot):
    record = json.loads(pattern_path(shot).read_text())
    if (
        record["shot"] != shot
        or record["revision"] != REVISION
        or tuple(record["poses"]) != TRIAL[shot]
        or set(record["people"]) != set(CAST[shot])
    ):
        raise ValueError("Wrong fitting clock or cast")
    pieces = {
        (who, tag): draft(record["people"][who][tag], bare=bare_wrist(shot, who, tag))
        for who in CAST[shot]
        for tag in TAGS
    }
    if has_watch(shot):
        # The left cuff now sits farther up the thicker forearm.
        shirt, coat = pieces["Senior", ".L"]
        pieces["Senior", ".L"] = shirt * 0.85, coat * 0.64
    return pieces


def panel(a, label, q, *, stock=None):
    from sweep_barrel import close_coat

    tag = label[-2:]
    if tag not in TAGS or label[:-2] not in ("Set sleeve", "Barrel cuff"):
        return
    band, outer = patterns(stock or a.shot)[a.who, tag]
    if label.startswith("Set sleeve"):
        delta = close_coat(q, a.axes, outer)
        if not hasattr(a, "sleeve_deltas"):
            a.sleeve_deltas = {}
        a.sleeve_deltas[tag] = (q.copy(), delta)
        q[:] += delta
    else:
        if not hasattr(a, "fitted_cuffs"):
            a.fitted_cuffs = set()
        q[:] = take_in(q, a.axes, band)
        a.fitted_cuffs.add(tag)


def confirm(actors, shot):
    for who in CAST[shot]:
        a = actors[who]
        if getattr(a, "fitted_cuffs", None) != set(TAGS) or set(
            getattr(a, "sleeve_deltas", {})
        ) != set(TAGS):
            raise ValueError((shot, who, "Check the shirt and jacket on each wrist"))
    return REVISION


def measure(shot, a):
    import bpy
    from mathutils.bvhtree import BVHTree
    from sweep_foldcheck import part
    from izakaya_palm import read
    from cheers_tailoring import ROWS
    from score import LENGTH

    if a.take.F != LENGTH[shot]:
        raise ValueError("A different source clock needs retiming")
    parts = {
        tag: (a.surfaces["Arm" + tag], a.surfaces["Barrel cuff" + tag], part(a, "Sleeve hem" + tag))
        for tag in TAGS
    }
    readings = {s: [] for s in parts}
    for i in TRIAL[shot]:
        bpy.context.scene.frame_set(i)
        g = bpy.context.evaluated_depsgraph_get()
        for s, (skin, band, hem) in parts.items():
            arm = BVHTree.FromObject(skin, g)
            cuff = BVHTree.FromObject(band, g)
            ring = read(band.evaluated_get(g).data)[: 16 * 68].reshape(16, 68, 3)[list(ROWS)]
            outside = read(hem.evaluated_get(g).data)[: 16 * 68].reshape(16, 68, 3)[-1]

            def d(tree, pts):
                return [round(1000 * tree.find_nearest(p)[-1], 3) for p in pts]

            readings[s].append(
                dict(
                    tick=i, d=[d(arm, q) for q in ring], lip=d(cuff, outside), under=d(arm, outside)
                )
            )
    return readings


def dress(work, shot, who, stage):
    from sweep_probe import prepare, takes
    import sweep_barrel

    t = next(t for t in takes(work, shot) if t.who == who)
    if stage == "both":
        return prepare(t, work)

    def bandfit(actor, label, q):
        if stage is not None and label.startswith("Barrel cuff"):
            tag = label[-2:]
            allowance = shirt_cut(
                measure_sectors([r["d"] for r in stage[tag]]), bare_wrist(shot, who, tag)
            )
            q[:] = take_in(q, actor.axes, allowance)

    with patch.object(sweep_barrel, "tailor_panel", bandfit), patch.object(
        sweep_barrel, "move_button", lambda a, k, pos: pos
    ):
        return prepare(t, work)


def redraft(work, shot):
    stock = {}
    shirts = {}
    for who in CAST[shot]:
        stock[who] = measure(shot, dress(work, shot, who, None))
        shirts[who] = measure(shot, dress(work, shot, who, stock[who]))
    return calibrate(shot, stock, shirts)


def inspect(work, shot, ticks=None, scans=None):
    import bpy
    from score import LENGTH
    from sweep_barrel_check import gauge, summarize
    from sweep_birthday import Rehearsal

    ticks = range(1, LENGTH[shot] + 1) if ticks is None else ticks
    results = {}
    table = {}
    shirt = None
    for who in CAST[shot]:
        actor = dress(work, shot, who, "both")
        if actor.take.F != LENGTH[shot] or (actor.shot, actor.who) != (shot, who):
            raise ValueError("Check the actor and the edit clock")
        probes = {tag: gauge(actor, tag) for tag in TAGS}
        rehearsal = Rehearsal(actor) if scans else None
        samples = {tag: [] for tag in TAGS}
        for tick in ticks:
            bpy.context.scene.frame_set(tick)
            graph = bpy.context.evaluated_depsgraph_get()
            for tag, read in probes.items():
                row = read(tick, graph)
                samples[tag].append(row)
                if row["touch"] and (
                    set(row["touch"]) - {"sleeve/arm", "inside/arm"}
                    or not row["nearest"]
                    or row["nearest"][0] <= 150
                ):
                    print("REVIEW", shot, who, tag, tick, row["touch"], row["nearest"], flush=True)
            if rehearsal:
                rehearsal.frame(tick, graph)
            if tick % 25 == 0:
                print("CUFFS", shot, who, tick, flush=True)
        if rehearsal:
            if contact := rehearsal.save(scans):
                table[who] = contact
            if who == "Senior" and shot in ("15", "26", "27"):
                shirt = rehearsal.front
        pair = results[who] = {}
        for tag in TAGS:
            item = dict(shot=shot, who=who, readings=samples[tag])
            summary = pair[tag] = summarize(item, ticks)
            if who == "Senior" and tag == ".L" and has_watch(shot):
                from sweep_watchseat import receipt

                summary["watch"] = receipt(samples[tag], ticks)
            print(
                "AUDIT",
                shot,
                who,
                tag,
                summary["edge_mm"],
                summary["jacket_to_shirt_mm"],
                len(summary["upper_contact_ticks"]),
                flush=True,
            )
    report = dict(shot=shot, revision=REVISION, people=results, place_setting=table)
    if shirt:
        report["shirt"] = shirt
    return report


def check(report, shot):
    from score import LENGTH
    from sweep_barrel import verify_range

    if (
        report["shot"] != shot
        or report["revision"] != REVISION
        or set(report["people"]) != set(CAST[shot])
    ):
        raise ValueError("Mismatched sleeve test")
    for who in CAST[shot]:
        pair = report["people"][who]
        if set(pair) != set(TAGS):
            raise ValueError("A wrist is missing")
        for tag, fitted in pair.items():
            if fitted["checked"] != LENGTH[shot] or fitted["ticks"] != [1, LENGTH[shot]]:
                raise ValueError((shot, who, tag, "Incomplete gesture"))
            for name in ("shirt_mm", "edge_mm", "jacket_to_shirt_mm", "jacket_to_arm_mm"):
                verify_range(fitted[name])
            if who == "Senior" and tag == ".L" and has_watch(shot):
                from sweep_watchseat import check as watch_check

                watch_check(fitted.get("watch", {}), LENGTH[shot])
            elif "watch" in fitted:
                raise ValueError("Unexpected watch in the fitting")
            contact = fitted["upper_contact_ticks"]
            nearest = fitted["closest_upper_contact_mm"]
            if (
                contact != sorted(set(contact))
                or any(i < 1 or i > LENGTH[shot] for i in contact)
                or (bool(contact) != (nearest is not None))
                or (contact and not (np.isfinite(nearest) and nearest > 150))
            ):
                raise ValueError("Check wrist contacts")
    if shot in ("15", "26", "27"):
        shirt = report.get("shirt")
        if not shirt:
            raise ValueError("Inspect both shirt fronts under the outer layer")
        if (
            shirt["frames"] != LENGTH[shot]
            or set(shirt["sides"]) != set(TAGS)
            or any(row["tested"] <= 0 or row["review"] for row in shirt["sides"].values())
        ):
            raise ValueError("Inspect the shirt through both armholes")
    if shot == "26":
        import sweep_birthday

        sweep_birthday.check(report["place_setting"])
    return 2 * len(CAST[shot]) * LENGTH[shot]


def require(takes, reports, rig):
    """Reject any mixed print in a shot cut for both sleeves."""
    from score import LENGTH
    from sweep_waiting import REVISION as waiting, RETURN

    if set(reports) != set(CAST):
        raise ValueError("Incomplete set of sleeve checks")
    count = 0
    for shot in CAST:
        take = takes[shot]
        if (
            not take["settings"]
            or {r.get("paired_cuffs") for r in take["settings"]} != {REVISION}
            or take["count"] != LENGTH[shot]
        ):
            raise ValueError((shot, "The full gesture must wear the fitted sleeves"))
        if has_watch(shot):
            import sweep_watchseat

            if {r.get("watch_seat") for r in take["settings"]} != {sweep_watchseat.REVISION}:
                raise ValueError((shot, "Check Senior's watch in every print"))
        elif any("watch_seat" in r for r in take["settings"]):
            raise ValueError((shot, "Unexpected watch in the print"))
        if shot in ("26", "27") and any(
            r.get("tucked_for_clap") is not True for r in take["settings"]
        ):
            raise ValueError("Check the shirt during applause")
        count += check(reports[shot], shot)
        for who, sides in reports[shot]["people"].items():
            for tag, fit in sides.items():
                if fit["upper_contact_ticks"]:
                    raise ValueError((shot, who, tag, "Inspect contacts inside the upper sleeve"))
    import sweep_gesture, sweep_reverse

    if takes["27"].get("reverse_ticks") != list(sweep_reverse.TICKS):
        raise ValueError("Check the birthday reverse angle")
    if takes["27"].get("applause_pad_ticks") != [
        *range(95, 108),
        *range(210, 223),
        *range(253, 291),
    ]:
        raise ValueError("Check Junior's upper arm during the three applause phrases")
    first = rig["29a"]["actors"]["Bob"].get("clap_trim")
    if first != {"ticks": list(range(85, 93)), "pair_change_mm": 7.0} or {
        r.get("first_clap_mm") for r in takes["29a"]["settings"]
    } != {7.0}:
        raise ValueError("Check the first clap at the register")
    motion = sweep_gesture.check(
        {who: actor["free_hand"] for who, actor in rig["21"]["actors"].items()}
    )
    if any(r.get("raised_pad") is not True for r in takes["21"]["settings"]):
        raise ValueError("Check the carrying shoulder")
    if any(r.get("lantern_load") is not True for r in takes["21"]["settings"]):
        raise ValueError("Check the lantern sleeve")
    elbow = rig["21"]["actors"]["Senior"]["arms"][".R"]
    if not 0 < elbow["elbow_deg"] <= 112 or not 0 <= elbow["wrist_deg"] <= 32:
        raise ValueError("Check the unloaded elbow on landing")
    if {r.get("free_hand") for r in takes["21"]["settings"]} != {motion}:
        raise ValueError("The free hands in the jump were not updated")
    if {r.get("waiting") for r in takes["26"]["settings"]} != {waiting}:
        raise ValueError("Older pose in the birthday shot")
    for who, handover in RETURN.items():
        actor = rig["26"]["actors"][who]
        rest = actor["waiting"]
        clap = actor["applause"]
        # A compressed crease can come from the elbow returning too
        # late even if the palm reaches its mark and the watch fits.
        if who == "Senior" and not 0 < actor["arms"][".L"]["elbow_deg"] <= 120:
            raise ValueError("Check the elbow path between the wish and the first clap")
        first = rest["first_clap_tick"]
        if (
            rest["revision"] != waiting
            or rest["return_tick"] != handover
            or set(rest["arms"]) != set(TAGS)
            or first != min(map(int, reports["26"]["place_setting"][who]["near_mm"]))
            or not handover <= clap["from_tick"] < first
            or clap["finger_keys"] != 30
            or not 0 <= clap["max_relative_error_mm"] <= 0.001
            or any(not 0 < row["peak_extra_step_mm"] <= 9 for row in rest["arms"].values())
        ):
            raise ValueError((who, "Check the handover to the first clap"))
    pauses = sum(record["rest"]["frames"] for record in reports["26"]["place_setting"].values())
    links = "、".join(f"[{k}](kanpai-sweep-cuffs-{k}.json)" for k in sorted(CAST))
    return (
        f"第 {links} 鏡共查 {count:,} 個單側腕部影格，分開量左右兩手的襯衫與外套。"
        f"許願時另查左右手與餐具。前輩和後輩共 {pauses} 個靠桌影格，"
        "逐格追蹤中指和無名指的高度與水平位移，再核對第一次拍手的時機。"
        "第 27 鏡第 41 至 108 格的反打已逐格確認前景三人的攝影機可見性。"
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("shot", choices=CAST)
    parser.add_argument("out", type=Path)
    parser.add_argument("--redraft", action="store_true")
    parser.add_argument(
        "--scans",
        type=Path,
        help="Also retain the section scans. Required for shots 15, 26 and 27.",
    )
    opts = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if opts.shot == "27":
        import applause

        applause.install()
    if opts.redraft:
        data = redraft(opts.work, opts.shot)
    else:
        if opts.shot in ("15", "26", "27") and not opts.scans:
            parser.error("Use --scans to check the place setting or shirt")
        data = inspect(opts.work, opts.shot, scans=opts.scans)
        check(data, opts.shot)
    with opts.out.open("x") as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write("\n")
