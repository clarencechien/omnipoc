"""Move the typing hands past the desk edge before rotating them down (04).

Distances are in metres. Keep the finger recording in wrist coordinates
and reconstruct the two arm segments with the original pole, transported
with the shoulder-to-wrist direction. One shot uses this path.
"""

import numpy as np

REVISION = "withdraw before lowering v2"
BEATS = {".R": 56, ".L": 64}
DURATION = 28


def profile(settings):
    import sweep_keys

    if settings.get("desk_release") != REVISION or settings.get("keycaps") != sweep_keys.REVISION:
        raise ValueError("Check the revised typing hands and desk")


def pulse(ticks, center, radius=DURATION):
    # Two continuous derivatives where the correction rejoins the take.
    x = np.clip((np.asarray(ticks) - center) / radius, -1.0, 1.0)
    return np.where(abs(x) < 1, np.cos(x * np.pi * 0.5) ** 3, 0.0)


def release(t):
    from joints import angle, unit, aim, mul, T, length, vec, partial, smooth
    from sweep_motion import hinge

    if (t.shot, t.who) != ("04", "Lead") or t.props or hasattr(t, "desk_release"):
        raise ValueError("Check the empty hands before turning away from the screen")
    ticks = np.arange(1, t.F + 1)
    for tag, beat in BEATS.items():
        sign = -1 if tag == ".R" else 1
        upper, fore, twist, wrist = [n + tag for n in ("Arm", "Forearm", "Twist", "Wrist")]
        sh, el, w = (t.at(k) for k in (upper, fore, wrist))
        # Start at the sides of the keyboard. Fingers carry on pointing
        # forward as the wrists draw apart and the chair begins its turn.
        motion = vec(
            sign * 0.113 * pulse(ticks, beat - 2),
            0.103 * pulse(ticks, beat),
            0.041 * pulse(ticks, beat - 1),
        )
        if tag == ".L":
            # Two deep strokes would bottom out the key switches. Support
            # the wrist slightly without changing the individual fingers.
            motion[:, 2] += 0.00084 * pulse(ticks, 11, 6) + 0.00465 * pulse(ticks, 28, 8)
        dest = w + mul(T(t.world[:, :3, :3]), motion)
        # Once clear, let both hands fall alongside the rotating chair.
        # Keep this second, slower offset in the *actor* frame.
        x = np.clip((ticks - beat + 9.0) / 24.0, 0.0, 1.0)
        free = x**3 * (10.0 + x * (-15.0 + 6.0 * x))
        dest[:, 0] += sign * 0.068 * free
        pole = mul(aim(w - sh, dest - sh), el - sh)
        e = hinge(sh, dest, t.L(upper), length(el - w), pole)
        turn = aim(w - el, dest - e)
        hand = t.at(wrist, 1) - w
        flat = unit([-0.52 * sign, -0.82, 0.2])
        align = partial(aim(hand, flat), 0.85 * pulse(ticks, beat + 2))
        # Let the fingers trail the forearm by two frames. Near the lip
        # gently limit extension, with room for the later collar solve.
        relaxed = unit([0.08 * sign, -0.31, -0.94])
        align = partial(aim(mul(align, hand), relaxed), smooth((ticks - beat + 8.0) / 28.0)) @ align
        current = mul(align, hand)
        error = angle(current, dest - e)
        limit = np.maximum(np.radians(27.0), angle(hand, w - el))
        limit -= np.radians(6.8) * pulse(ticks, beat + 3)
        correction = np.maximum(0, 1.0 - limit / np.maximum(error, 1.0e-8))
        align = partial(aim(current, dest - e), correction) @ align
        t.place(upper, aim(el - sh, e - sh) @ t.R[upper])
        t.place(fore, turn @ t.R[fore])
        t.place(twist, turn @ t.R[twist])
        for name in t.parents:
            if name.endswith(tag) and name.startswith(("Wrist", "Finger")):
                t.place(name, align @ t.R[name])
        if length(t.at(wrist) - dest).max() > 1.0e-7:
            raise ValueError("Unexpected desk wrist drift")
    t.desk_release = REVISION


def scan(work, *, original=False, ticks=None):
    """Inspect the evaluated hands, nails, keyboard, lower desktop and chair."""
    from contextlib import nullcontext
    from unittest.mock import patch
    import bpy
    import sweep_stage  # Set the shared Quest and Casting import paths in Blender.
    from score import LENGTH
    from sequence import compact_pages
    from sweep_contact import frame_range, mesh, tree, span, apart
    from sweep_probe import desks, frame_contacts
    from sweep_render import build

    compact_pages(14)
    n = LENGTH["04"]
    keys = frame_range("04", ticks if ticks is not None else range(1, n + 1))
    with (
        patch("sweep_desk.release", lambda t: None) if original else nullcontext(),
        patch("sweep_pocket.active", lambda t: False) if original else nullcontext(),
    ):
        stage = build(work, "04")
    stations = desks(stage, None)
    actor, _, _ = stations["Lead"]
    if original == hasattr(actor.take, "desk_release"):
        raise ValueError("Check the desk wrist path")
    skin = {s: [actor.surfaces["Arm" + s]] for s in BEATS}
    for ob in actor.rig.children:
        if ob.type != "MESH" or ob.hide_render:
            continue
        for s in BEATS:
            if ob.name.startswith("Nail Finger.") and (".3" + s) in ob.name:
                skin[s].append(ob)
    if any(len(items) != 6 for items in skin.values()):
        raise ValueError("Expected both hands and ten nails")
    fittings = ("Terminals", "Night table | reports", "Swivel", "Trouser fronts")
    parts = {
        label: [
            o
            for o in stage.s.objects
            if o.type == "MESH" and not o.hide_render and o.name.startswith(label)
        ]
        for label in fittings
    }
    if any(not values for values in parts.values()):
        raise ValueError(("Check the office set", {k: len(v) for k, v in parts.items()}))
    fixed = {}
    fingers = {s: [] for s in BEATS}
    nearest = {s: [1.0e6, 0] for s in BEATS}
    props = []
    table = []
    travel = []
    pairs = 0
    for i in keys:
        stage.goto(i, (i - 1) / (n - 1))
        if not original:
            if stage.keyboard_tick != i:
                raise ValueError("Missing hand pose")
            travel.append(stage.depressed)
        near = frame_contacts(stations, i)["Lead"]
        for name, _zone, _mm, _vertices, _faces in near.get("touch", ()):
            table.append([i, name])
        graph = bpy.context.evaluated_depsgraph_get()

        def pack(objects):
            bits = [mesh(ob, graph, np.eye(4)) for ob in objects]
            return span(np.vstack([v for v, f in bits])), tree(bits)

        objects = {}
        for label, items in parts.items():
            if label == "Night table | reports" or (original and label == "Terminals"):
                if label not in fixed:
                    fixed[label] = pack(items)
                objects[label] = fixed[label]
            else:
                objects[label] = pack(items)
        for tag, items in skin.items():
            q, hand = pack(items)
            for label, (box, thing) in objects.items():
                pairs += 1
                if not apart(q, box) and hand.overlap(thing):
                    props.append([i, tag, label])
            # Only the top and near edge matter on this side. A negative
            # value is below the top and behind the edge. After lowering,
            # a hand can be entirely under the desk; use frame_contacts
            # above to check the complete, finite solid.
            v, _ = mesh(items[0], graph, np.eye(4))
            board = stations["Lead"][1]
            distance = 1000 * float(np.maximum(v[:, 1] - board.high, v[:, 2] - board.top).min())
            if distance < nearest[tag][0]:
                nearest[tag] = [round(distance, 4), i]
            if any(
                tick == i
                and (
                    name.startswith("Arm" + tag)
                    or name.startswith("Nail Finger.")
                    and ".3" + tag in name
                )
                for tick, name in table
            ):
                fingers[tag].append(i)
        if i % 25 == 0 or len(keys) < 18:
            print("DESK", i, nearest, len(table), props[-2:], flush=True)
    stage.close()
    return dict(
        shot="04",
        revision="initial" if original else REVISION,
        ticks=[keys[0], keys[-1]],
        checked=len(keys),
        parts={k: len(v) for k, v in parts.items()},
        pairs=pairs,
        hands=fingers,
        solid=table,
        other=props,
        nearest_mm_at_tick=nearest,
        keyboard_mm=travel,
    )


def keypresses(rows):
    """Validate animated key observations even across pickup boundaries."""
    import sweep_keys
    from score import LENGTH

    if not isinstance(rows, list) or len(rows) != LENGTH["04"]:
        raise ValueError("Need key travel on every pose")
    layout = {tuple(c[:2]) for c in sweep_keys.LAYOUT}
    touches = []
    for tick, values in enumerate(rows, 1):
        if not isinstance(values, list):
            raise ValueError("Missing keyboard readings")
        seen = set()
        for key in values:
            if not isinstance(key, list) or len(key) != 3:
                raise ValueError("Bad key reading")
            r, j, d = key
            if (
                type(r) is not int
                or type(j) is not int
                or (r, j) not in layout
                or (r, j) in seen
                or type(d) not in (float, int)
                or not 0.0 < d <= sweep_keys.TRAVEL
            ):
                raise ValueError(("Key travel", tick, key))
            touches.append((tick, d))
            seen.add((r, j))
    if (
        not touches
        or max(t for t, d in touches) > 45
        or not any(t == 28 and d > 2.0 for t, d in touches)
    ):
        raise ValueError("Check that the fingers leave the keyboard after typing")
    return len(set(t for t, d in touches)), max(d for t, d in touches)


def check(doc):
    """Distinguish a human-visible side view from complete mesh evidence."""
    from score import LENGTH

    n = LENGTH["04"]
    if set(doc) != {"initial", "final"}:
        raise ValueError("Need both desk scans")
    initial, final = doc["initial"], doc["final"]
    for row, version in ((initial, "initial"), (final, REVISION)):
        if (
            (row["shot"], row["revision"], row["ticks"], row["checked"])
            != ("04", version, [1, n], n)
            or set(row["parts"])
            != {"Terminals", "Night table | reports", "Swivel", "Trouser fronts"}
            or row["parts"].get("Terminals") != 4
            or any(type(count) is not int or count <= 0 for count in row["parts"].values())
            or row["pairs"] != n * len(row["parts"]) * len(BEATS)
            or set(row["nearest_mm_at_tick"]) != set(BEATS)
            or any(
                not np.isfinite(mm) or not 1 <= tick <= n
                for mm, tick in row["nearest_mm_at_tick"].values()
            )
        ):
            raise ValueError("Check both hands against every solid on all 117 frames")
    if (
        initial["parts"] != final["parts"]
        or initial["hands"] != {".R": list(range(48, 59)), ".L": list(range(57, 67))}
        or any(
            [i, "Arm" + tag + " | Lead"] not in initial["solid"]
            for tag, ts in initial["hands"].items()
            for i in ts
        )
        or not any(
            tick == 28 and tag == ".L" and label == "Terminals"
            for tick, tag, label in initial["other"]
        )
        or not any(row[2] == "Swivel" for row in initial["other"])
        or not any(row[2] == "Trouser fronts" for row in initial["other"])
    ):
        raise ValueError("Check the original desk and chair crossings")
    if (
        final["solid"] != []
        or final["other"] != []
        or final["hands"] != {s: [] for s in BEATS}
        or any(mm <= 0 for mm, tick in final["nearest_mm_at_tick"].values())
    ):
        raise ValueError("Hands or clothes crossed an office surface")
    return keypresses(final["keyboard_mm"])


def require(take, doc, rig):
    from score import LENGTH

    hits, depth = check(doc)
    row = doc["final"]
    if take["count"] != LENGTH["04"] or not take.get("settings"):
        raise ValueError("Missing 04 release")
    for p in take["settings"]:
        profile(p)
    strokes = take.get("keyboard_mm")
    keypresses(strokes)
    for before, after in zip(row["keyboard_mm"], strokes, strict=True):
        if [(r, c) for r, c, d in before] != [(r, c) for r, c, d in after] or any(
            abs(b[2] - a[2]) > 0.025 for b, a in zip(before, after, strict=True)
        ):
            raise ValueError("Key travel changed after fitting")
    actor = rig["04"]["actors"]["Lead"]
    if (
        actor["ticks"] != LENGTH["04"]
        or actor["max_joint_gap_mm"] > 0.001
        or set(actor["arms"]) != set(BEATS)
        or any(
            not (
                0 <= a["wrist_deg"] <= 34.0
                and 0 <= a["elbow_deg"] <= 130.0
                and all(0 <= d[0] <= 8.0 for d in a["peak_step_deg_at_tick"].values())
            )
            for a in actor["arms"].values()
        )
    ):
        raise ValueError("Revisit the desk wrist and elbow motion")
    return (
        f"第 [04 鏡](kanpai-sweep-desk.json)拍了 {row['checked']} 格，其中 {hits} 格有按鍵下沉，最深 {depth:.2f} 毫米。"
        f"收手後也繼續量。雙臂和指甲對電腦、文件、轉椅及褲管共檢查 {row['pairs']} 次，沒有測到相交。"
        "另查了桌板及桌緣。[從側面與桌下看](kanpai-sweep-edge.jpg)"
    )


if __name__ == "__main__":
    from pathlib import Path
    import sys, argparse, json

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--initial", action="store_true")
    parser.add_argument("--ticks", nargs="+", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    result = scan(args.work, original=args.initial, ticks=args.ticks)
    with args.out.open("x") as dst:
        json.dump(result, dst, allow_nan=False, indent=2)
        dst.write("\n")
