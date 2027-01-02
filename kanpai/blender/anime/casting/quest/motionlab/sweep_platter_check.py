"""Check the entire birthday scene, including both cameras and all six wrists.

Blender -- WORK OUT.json. Use --part to run or resume one of the four checks.
"""

import argparse, json, sys, tempfile
from pathlib import Path
import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]
import sweep_platter as plate
import sweep_nearby as nearby
from sweep_gesture import tips
from joints import point
from score import LENGTH

TICKS = list(range(1, LENGTH["10"] + 1))
FIRST = {"Junior": 45, "Senior": 53}
PIECES = (*plate.PEOPLE, "neighbours")
INNER = ("Barrel cuff", "Shirt sleeve lining", "edge")
OUTER = ("Set sleeve", "lining", "Sleeve hem")
LAYERS = ("Arm", *INNER, *OUTER)
PAIRS = [("Arm", k) for k in (*INNER, *OUTER)] + [(p, q) for p in INNER for q in OUTER]


class Cuff:
    """Test Blender's final triangulation, independent of object visibility."""

    def __init__(self, a, tag):
        from cheers_tailoring import WATCH

        self.group = nearby.arm_surfaces(a, tag)
        self.tag = tag
        self.watch = sorted(WATCH) if (a.who, tag) == ("Senior", ".L") else []
        if set(self.group) != set(LAYERS) | set(self.watch):
            raise ValueError((a.who, tag, "Missing part", list(self.group)))
        self.checks = PAIRS + [(k, q) for k in self.watch for q in LAYERS]
        self.report = dict(
            parts=sorted(self.group),
            crossings=[],
            count=0,
            self_tests=0,
            layer_tests=0,
            watch_tests=0,
        )
        self.rows = []
        self.who = a.who
        self.report["trim_mm"] = round(
            float(np.max(np.linalg.norm(a.sleeve_deltas[tag][1] * a.axes, axis=2))) * 1000, 4
        )

    def __call__(self, graph, i):
        from inspect_fives import Surface
        from sweep_barrel_check import summarize
        from cheers_tailoring import ROWS
        from sweep_watchseat import receipt

        layers = {k: Surface(*v, graph) for k, v in self.group.items()}
        item = self.report
        if i != item["count"] + 1:
            raise ValueError("Sample the cuffs in order")
        item["count"] += 1
        contacts = item["crossings"]
        skin = layers["Arm"]
        if n := skin.self_hits():
            contacts.append([i, "self", "Arm", n])
        item["self_tests"] += 1
        touch = {}
        for k, q in self.checks:
            if n := layers[k].overlaps(layers[q]):
                contacts.append([i, k, q, n])
                touch[k + "/" + q] = n
        item["layer_tests"] += len(PAIRS)
        watch = len(self.checks) - len(PAIRS)
        item["watch_tests"] += watch

        def ring(key):
            return layers[key].vertices[: 16 * 68].reshape(16, 68, 3)

        def distance(key, points):
            tree = layers[key].tree()
            return [round(float(tree.find_nearest(v)[-1]) * 1000, 3) for v in points]

        under = ring("Barrel cuff")[list(ROWS)]
        outer = ring("Sleeve hem")[-1]
        d = [distance("Arm", row) for row in under]
        lip = distance("Barrel cuff", outer)
        self.rows.append(
            dict(tick=i, d=d, under=distance("Arm", outer), lip=lip, watch=watch, touch=touch)
        )
        if i == plate.COUNT:
            if contacts:
                print("REVIEW", self.who, self.tag, contacts[:20], flush=True)
                return [[min(row), max(row)] for row in (d[-1], lip)]
            item["dress"] = summarize(dict(shot="10", who=self.who, readings=self.rows), TICKS)
            if self.watch:
                item["watch"] = receipt(self.rows, TICKS)
        return [[min(row), max(row)] for row in (d[-1], lip)]


class Inspection:
    def __init__(self):
        self.report = {}

    def __call__(self, a, cam, graph, i):
        from sweep_audit import projected_xy

        who = a.who
        t = a.take
        item = self.report
        tag = plate.TAGS.get(who)
        if i == 1:
            plate.require_actor(a, who)
            self.sides = {s: Cuff(a, s) for s in plate.HANDS}
            item.update(folds=a.platter_folds, cuffs={s: c.report for s, c in self.sides.items()})
            if tag:
                item["insert"] = dict(
                    motion=t.platter_proof, start_px=[], new_px=[], skin_mm=[], edge_mm=[]
                )
                self.after = tips(t, tag)
            if who == "Lead":
                item["reply"] = t.platter_wave
            if who == "Senior":
                item["arc"] = t.platter_arc
        rims = {s: c(graph, i) for s, c in self.sides.items()}
        if tag and i <= plate.LAST:
            rec = item["insert"]
            rec["skin_mm"].append(rims[tag][0])
            rec["edge_mm"].append(rims[tag][1])
            eye = cam.evaluated_get(graph)
            clip = np.asarray(
                eye.calc_matrix_camera(graph, x=1280, y=720) @ eye.matrix_world.inverted()
            )
            for name, track in (("start_px", t.platter_start), ("new_px", self.after)):
                xy = projected_xy(clip, point(t.world[i - 1], track[i - 1]))
                rec[name].append(round(float(np.ptp(xy[:, 0])), 3))
        if i % 25 == 0 or i in (1, 39, 41, 61, 62, 218):
            print(
                "CUFF",
                who,
                i,
                *(list(row.report["crossings"][:2]) for row in self.sides.values()),
                flush=True,
            )


def analyse(work, part):
    from party import LAST_SERVICE_FRAME
    import sweep_applause

    if plate.LAST != LAST_SERVICE_FRAME or plate.COUNT != len(TICKS):
        raise ValueError("Check the service and reverse camera clocks")
    from sweep_stage import fitting

    with fitting("10"), tempfile.TemporaryDirectory(prefix="birthday-") as tmp:
        if part == "neighbours":
            return nearby.inspect(work, "10", TICKS)
        mark = Inspection()
        body = sweep_applause.inspect(work, part, TICKS, Path(tmp) / (part + ".json"), observe=mark)
    return dict(**mark.report, arms=body)


def record(pieces):
    return dict(
        shot="10",
        platter=plate.profile(),
        cast={k: pieces[k] for k in plate.PEOPLE},
        neighbours=pieces["neighbours"],
        units="Frames 1–61 follow the cake. start_px and new_px are the horizontal extent of five fingertip joints at 1280x720. skin_mm and edge_mm are the two extremes among 68 points on each shirt and jacket rim. Full-take dress results show the minimum, median and maximum. elbow_41_mm measures the elbow centre above the tabletop, before and after changing the approach.",
    )


def check_wardrobe(name, side, cuff):
    from sweep_barrel import verify_range
    import sweep_watchseat as watch
    from cheers_tailoring import WATCH

    worn = (name, side) == ("Senior", ".L")
    items = sorted([*LAYERS, *(WATCH if worn else [])])
    if (
        cuff["parts"] != items
        or cuff["crossings"]
        or cuff["count"] != plate.COUNT
        or cuff["self_tests"] != plate.COUNT
        or cuff["layer_tests"] != 15 * plate.COUNT
        or cuff["watch_tests"] != (len(WATCH) * len(LAYERS) * plate.COUNT if worn else 0)
        or not 0 < cuff["trim_mm"] <= 10
    ):
        raise ValueError((name, side, "Check the entire arm and both cuffs", cuff["crossings"][:3]))
    if worn:
        watch.check(cuff["watch"], plate.COUNT)
    elif "watch" in cuff:
        raise ValueError("Check the watch side")
    dress = cuff["dress"]
    if (
        dress["ticks"] != [1, plate.COUNT]
        or dress["checked"] != plate.COUNT
        or dress["upper_contact_ticks"]
        or dress["closest_upper_contact_mm"] is not None
    ):
        raise ValueError((name, side, "Check cuffs on both cameras"))
    for field in ("shirt_mm", "edge_mm", "jacket_to_shirt_mm", "jacket_to_arm_mm"):
        verify_range(dress[field])
    return dress


def check_arc(info):
    if (
        info["return_tick"] != 49
        or not 0 <= info["after_mm"] <= 0.001
        or not 0 < info["opening_deg"] < 18
        or not 0 < info["travel_mm"] < 200
        or not 0 < info["step_mm"] < 31
        or not 0 < info["elbow_41_mm"][0] < 30
        or not 90 < info["elbow_41_mm"][1] < 130
    ):
        raise ValueError(("Check the left elbow over the table", info))


def check_hand(name, tag, record, dress):
    move = record["motion"]
    if (
        move["hand"] != tag
        or move["return_tick"] != plate.END[name]
        or move["first"] != FIRST[name]
        or not 0 <= move["wrist_mm"] <= 0.001
        or not 0 <= move["after_mm"] <= 0.001
        or not 20 <= move["travel_mm"] <= 120
        or not 0 < move["step_mm"] < 14
    ):
        raise ValueError((name, "Review the turn and first clap", move))
    for kind, field in (("skin_mm", "edge_mm"), ("edge_mm", "jacket_to_shirt_mm")):
        gap = np.asarray(record[kind])
        lo, _, hi = dress[field]
        if (
            gap.shape != (plate.LAST, 2)
            or not np.isfinite(gap).all()
            or np.any(gap[:, 0] > gap[:, 1])
            or gap.min() < lo - 0.001
            or gap.max() > hi + 0.001
        ):
            raise ValueError((name, "Check the rim in the insert against the whole gesture"))
    widths = np.asarray([record["start_px"], record["new_px"]])
    if (
        widths.shape != (2, plate.LAST)
        or not np.isfinite(widths).all()
        or (widths < 0).any()
        or np.any(widths[1, :18] < widths[0, :18] + 30)
        or not np.allclose(*widths[:, plate.END[name] - 1 :], atol=0.001, rtol=0)
    ):
        raise ValueError((name, "Review the fingertip spread and return"))
    return np.median(widths[:, :18], axis=1).round(1).tolist()


def check_reply(row):
    before, after = row["little_index_deg"]
    if (
        not 0 <= row["wrist_mm"] <= 0.001
        or not 0 <= row["outside_mm"] <= 0.001
        or not 0 < row["step_mm"] < 5
        or len(row["travel_mm"]) != 5
        or any(not 2 < value < 35 for value in row["travel_mm"])
        or not 0 < before < 9
        or not 16 < after < 32
    ):
        raise ValueError(("Check the birthday wave", row))


def check_piece(part, row, base):
    from sweep_sections import require_fit

    if part == "neighbours":
        if row != dict(shot="10", coverage=nearby.expected("10"), ticks=TICKS, hits=[]):
            raise ValueError("Check both people reaching toward the guest in the middle")
        return
    if (
        part not in plate.PEOPLE
        or set(row["cuffs"]) != set(plate.HANDS)
        or row["folds"] != plate.folds_for(part)
    ):
        raise ValueError((part, "Check hands and elbow corrections"))
    for s, cuff in row["cuffs"].items():
        check_wardrobe(part, s, cuff)
    arms = row["arms"]
    if (
        arms["ticks"] != TICKS
        or arms["who"] != part
        or arms["shot"] != "10"
        or arms["props"] != len(TICKS) * 410
        or arms["between_hands"] != len(TICKS) * 25
        or len(set(arms["surfaces"])) != 10
        or any(arms[key] for key in ("intersections", "arm_rays", "desk"))
    ):
        raise ValueError((part, "Check hands, table and glassware"))
    require_fit(arms["sections"], len(TICKS))
    if part == "Senior":
        check_arc(row["arc"])
    if part not in plate.TAGS:
        check_reply(row["reply"])
        if arms["nearest_mm"] or "insert" in row:
            raise ValueError("Unexpected clap on the lead")
        return
    prior = base[part]["nearest_mm"]
    if min(map(int, prior)) != FIRST[part] or arms["nearest_mm"] != prior:
        raise ValueError(
            (part, "Check every clap against the first fitting", prior, arms["nearest_mm"])
        )
    tag = plate.TAGS[part]
    return check_hand(part, tag, row["insert"], row["cuffs"][tag]["dress"])


def check(data, base):
    if (
        data.get("platter") != plate.profile()
        or data["shot"] != "10"
        or set(data["cast"]) != set(plate.PEOPLE)
        or len(TICKS) != plate.COUNT
    ):
        raise ValueError("Need the full birthday fitting")
    check_piece("neighbours", data["neighbours"], base)
    out = {}
    for who, record in data["cast"].items():
        width = check_piece(who, record, base)
        if width:
            out[who] = width
    nearby.check_cake({name: data["cast"][name]["arms"] for name in plate.TAGS})
    return out


def require(take, data, applause):
    plate.check_take(take)
    extent = check(data, applause)
    arc = data["cast"]["Senior"]["arc"]["elbow_41_mm"]
    return (
        f"[端蛋糕到三人全景](kanpai-sweep-platter.json)的 218 格都檢查三人六隻袖口、手臂內折和前輩的錶。"
        f"前 18 格的指尖水平跨度中位數，後輩左手從 {extent['Junior'][0]} 增至 {extent['Junior'][1]} 像素，"
        f"前輩右手從 {extent['Senior'][0]} 增至 {extent['Senior'][1]} 像素。"
        f"第 41 格前輩左肘中心高出桌面的距離從 {arc[0]:.1f} 增至 {arc[1]:.1f} 毫米。"
        "兩人各次拍掌的取樣間距維持原值。主角揮手時五指分開彎曲，手腕保持原軌跡。"
    )


def assemble(parts):
    if (
        len(parts) != len(PIECES)
        or {p["part"] for p in parts} != set(PIECES)
        or any(p["profile"] != plate.profile() for p in parts)
    ):
        raise ValueError("Check each of the four parts and the wardrobe revision")
    return record({p["part"]: p["result"] for p in parts})


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("output", type=Path)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--part", choices=PIECES)
    mode.add_argument("--assemble", nargs=4, type=Path)
    args = ap.parse_args(argv)
    base = json.loads((M / "kanpai-sweep-applause.json").read_bytes())
    if args.assemble:
        data = assemble([json.loads(x.read_bytes()) for x in args.assemble])
    elif args.part:
        data = dict(part=args.part, profile=plate.profile(), result=analyse(args.work, args.part))
    else:
        data = record({k: analyse(args.work, k) for k in PIECES})
    encoded = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    out = json.loads(encoded)
    if args.part:
        print(check_piece(args.part, out["result"], base), flush=True)
    else:
        print(check(out, base), flush=True)
    with args.output.open("x", encoding="utf-8") as f:
        f.write(encoded + "\n")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:])
