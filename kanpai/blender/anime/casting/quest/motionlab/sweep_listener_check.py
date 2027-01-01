"""Inspect both sides of the people listening to the lead.

Blender -- WORK OUT SCANS 09 Senior
The same instance and clock are used for cloth sections, wristwatch,
fingertip support, table-edge clearance and collisions with the place setting.
"""

from pathlib import Path
import argparse, json, sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage  # Load the Quest and Casting paths in Blender.
import sweep_listener as moves
from score import LENGTH
import sweep_birthday as cake
import sweep_watchseat as watch


def pieces(actor):
    from sweep_foldcheck import part
    from inspect_service import surfaces

    found = {}
    for side in (".R", ".L"):
        for lab in ("Arm", "Set sleeve", "Sleeve hem", "Barrel cuff", "Shirt sleeve lining"):
            found[lab + side] = actor.surfaces[lab + side]
        found["lining" + side] = part(actor, "Lining | Set sleeve" + side)
    return surfaces(found.items())


def still_life(scene, shot):
    import bpy
    from types import SimpleNamespace
    from inspect_service import Surface, surfaces, service, pour
    from party import LISTENER_MUGS

    service(scene, SimpleNamespace(old=set(), birthday_service=False))
    objects = [v for v in scene.objects if v.name.startswith("Evening service")]
    for x, y, rot in LISTENER_MUGS[shot]:
        obj = pour((x, y, 0.817), rot)
        objects.extend(
            m for m in obj.children if m.name.startswith(("Tankard", "Rim", "Handle seat"))
        )
    items = surfaces((v.name, v) for v in objects)
    graph = bpy.context.evaluated_depsgraph_get()
    return {key: Surface(*pair, graph) for key, pair in items.items()}


def response(t):
    """Check which hand opens to the speaker, and when, on the final rig."""
    from joints import point, length, unit

    junior = t.who == "Junior"
    side = ".L" if junior else ".R"

    def mark(name, end=0):
        return point(t.world, t.at(name + side, end))

    v = mark("Wrist")
    palm = unit(np.cross(mark("Wrist", 1) - v, mark("Finger.2.1") - mark("Finger.5.1")))
    up = palm[:, 2] if junior else -palm[:, 2]
    cue = int(moves.beat(t).argmax())
    return dict(
        hand=side,
        travel_z_mm=round(1000 * float(np.ptp(v[:, 2])), 3),
        max_step_mm=round(1000 * float(length(np.diff(v, axis=0)).max()), 3),
        cue=cue + 1,
        palm_z=[round(float(up[i]), 4) for i in (0, cue, -1)],
    )


def inspect(work, scans, shot, who):
    import bpy
    from sweep_probe import prepare, takes, table_tree, clearance
    from sweep_table import PUB_TABLE
    from sweep_barrel_check import gauge, summarize
    from inspect_service import Surface

    if who not in moves.ACTORS[shot]:
        raise ValueError("Select one of the listeners")
    cast = {q.who: q for q in takes(work, shot)}
    t = cast[who]
    actor = prepare(t, work)
    n = LENGTH[shot]
    if t.F != n or t.listener != moves.REVISION:
        raise ValueError("Check the listener clock")
    scene = bpy.context.scene
    moves.check_cast(shot, {who: actor}, only=who)
    hero = prepare(cast["Lead"], work, scene=scene)
    facing = pieces(hero)
    rehearsal = cake.Rehearsal(actor)
    pads = cake.Pads(who, through=n)
    solid = table_tree(PUB_TABLE)
    checks = {side: gauge(actor, side) for side in (".R", ".L")}
    readings = {side: [] for side in checks}
    arms = pieces(actor)
    props = still_life(scene, shot)
    outcomes = []
    frames = range(1, n + 1)
    for tick in frames:
        scene.frame_set(tick)
        graph = bpy.context.evaluated_depsgraph_get()
        rehearsal.frame(tick, graph)
        for side, measure in checks.items():
            row = measure(tick, graph)
            readings[side].append(row)
            if row["touch"]:
                print("SLEEVE", shot, who, tick, side, row["touch"], row["nearest"], flush=True)
        opposite = {name: Surface(*part, graph) for name, part in facing.items()}
        for label, arm in arms.items():
            area = Surface(*arm, graph)
            if label == pads.arm:
                pads.read(tick, arm[0], graph, area.vertices)
            for name, body in opposite.items():
                if count := area.overlaps(body):
                    outcomes.append([tick, label, "Lead/" + name, count])
            for name, piece in props.items():
                if count := area.overlaps(piece):
                    outcomes.append([tick, label, name, count])
        for name, zone, mm, count, tri in clearance(actor, graph, PUB_TABLE, solid):
            if count or tri:
                outcomes.append([tick, name, "table", count, tri, mm])
        if tick % 24 == 0:
            print("CHECK", shot, who, tick, outcomes[:2], flush=True)
    rehearsal.save(scans)

    sleeves = {
        side: summarize({"readings": rows, "shot": shot, "who": who}, frames)
        for side, rows in readings.items()
    }
    result = dict(
        shot=shot,
        actor=who,
        frames=n,
        revision=t.listener,
        rest=pads.report(),
        wrists=sleeves,
        checks=len(arms) * len(props) * n,
        against_lead=len(arms) * len(facing) * n,
        touch=outcomes,
        reply=response(t),
    )
    if who == "Senior":
        result["watch"] = watch.receipt(readings[".L"], frames)
    return result


def check(shot, who, report):
    n = LENGTH[shot]
    props = 33 if shot == "09" else 26
    rest = report["rest"]
    pose = cake.Pads(who, through=n)
    if (
        who not in moves.ACTORS[shot]
        or report["actor"] != who
        or report["shot"] != shot
        or report["frames"] != n
        or report["revision"] != moves.REVISION
        or report["touch"]
        or report["checks"] != 12 * props * n
        or report["against_lead"] != 12 * 12 * n
        or rest["arm"] != pose.arm
        or rest["hold"] != [1, n]
        or rest["frames"] != n
    ):
        raise ValueError(("Incorrect listener or place setting", shot, who))
    cake.check_pads(who, rest)
    answer = report["reply"]
    if (
        answer["hand"] != {".L": ".R", ".R": ".L"}[pose.tag]
        or not 20 < answer["travel_z_mm"] < 120
        or not 0 < answer["max_step_mm"] < 12
    ):
        raise ValueError("Check the gesture of the free hand")
    target = {
        ("09", "Senior"): 35,
        ("28b", "Junior"): 62,
        ("28b", "Senior"): 86,
        ("12", "Junior"): 54,
        ("12", "Senior"): 90,
        ("13", "Junior"): 66,
        ("13", "Senior"): 111,
        ("28c", "Junior"): 39,
        ("28c", "Senior"): 75,
    }
    start, at, end = answer["palm_z"]
    if (
        answer["cue"] != target[shot, who]
        or not (-1 <= start < -0.1 and -1 <= end < -0.1)
        or not (0.45 < at <= 1 if who == "Junior" else -0.2 < at < 0.2)
    ):
        raise ValueError(("Check the response", shot, who, answer))
    if set(report["wrists"]) != {".R", ".L"}:
        raise ValueError("Check both wrists")
    for record in report["wrists"].values():
        if record["checked"] != n or record["ticks"] != [1, n] or record["upper_contact_ticks"]:
            raise ValueError(("Check the complete sleeve", shot, who))
    if who == "Senior":
        watch.check(report["watch"], n)
    return n


# These three controls use the same hand animation, cloth and clock. Only
# the guest spacing and arm swivel are switched off. The counts identify
# affected frames, irrespective of how finely a mesh was triangulated.
CONTROLS = {
    ("09", "Senior"): (5, 78, 82),
    ("28b", "Junior"): (19, 12, 36),
    ("28b", "Senior"): (56, 1, 116),
}


def validate_control(shot, who, control):
    affected = control["ticks"]
    if (
        control["frames"] != LENGTH[shot]
        or control["pairs"] != 144 * LENGTH[shot]
        or not affected
        or affected != sorted(set(affected))
        or (len(affected), affected[0], affected[-1]) != CONTROLS[shot, who]
    ):
        raise ValueError(("Check the two guests before making room", shot, who))
    cases = control["contacts"]
    if (
        not cases
        or not all(len(e) == 4 and e[2].startswith("Lead/") and e[3] > 0 for e in cases)
        or sorted({event[0] for event in cases}) != affected
    ):
        raise ValueError(("Check the earlier arm pairs", shot, who))


def earlier(shot, who, trial):
    if (trial["shot"], trial["actor"]) != (shot, who):
        raise ValueError("Wrong listener control")
    direct = trial["touch"]
    control = dict(
        frames=trial["frames"],
        pairs=trial["against_lead"],
        ticks=sorted({row[0] for row in direct}),
        contacts=direct,
    )
    validate_control(shot, who, control)
    return control


def collect(current, controls):
    result = {}
    for shot, cast in moves.ACTORS.items():
        result[shot] = {}
        for who in cast:
            name = f"{shot}-{who}.json"
            record = json.loads((current / name).read_bytes())
            check(shot, who, record)
            if (shot, who) in CONTROLS:
                record["before_separation"] = earlier(
                    shot, who, json.loads((controls / name).read_bytes())
                )
            result[shot][who] = record
    return result


def require(takes, records):
    if set(records) != set(moves.ACTORS):
        raise ValueError("Missing listeners")
    total = 0
    for shot, cast in moves.ACTORS.items():
        moves.require_settings(shot, takes[shot]["settings"])
        if set(records[shot]) != set(cast):
            raise ValueError("Missing supporting hand")
        for who in cast:
            record = records[shot][who]
            total += check(shot, who, record)
            if (shot, who) in CONTROLS:
                validate_control(shot, who, record["before_separation"])
            elif "before_separation" in record:
                raise ValueError("Unexpected control for listener")
    return f"[桌邊聽眾](kanpai-sweep-listeners.json)共 {total:,} 個角色影格，逐格檢查靠桌的指腹、回應主角的手、雙袖、前輩的錶帶和桌上餐具，並對照主角左右兩臂。"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("scans", type=Path)
    p.add_argument("shot", choices=moves.ACTORS)
    p.add_argument("actor")
    p.add_argument(
        "--control", action="store_true", help="Keep the first spacing for the contact comparison"
    )
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.control:
        from unittest.mock import patch

        if (args.shot, args.actor) not in CONTROLS:
            p.error("Choose 09 Senior or either guest in 28b")
        with patch.object(moves, "spacing", return_value=(0.0, 0.0, 0.0)):
            result = inspect(args.work, args.scans, args.shot, args.actor)
        earlier(args.shot, args.actor, result)
    else:
        result = inspect(args.work, args.scans, args.shot, args.actor)
    with args.output.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    if not args.control:
        print("LISTENER", check(args.shot, args.actor, result))
