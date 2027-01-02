"""Compare all ten arms against the panel and each moving slip of paper.

In Blender: sweep_notice_check.py -- WORK OUTPUT.json
Use the same dressed hand for both sets, in the same world coordinates.
"""

from pathlib import Path
import argparse, json, sys
import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]
import sweep_notices as paper
from score import LENGTH

HANDS = (".L", ".R")
ELEMENTS = 245
PANEL = 8


def pieces(who, hand):
    from sweep_nearby import counts

    return counts("20", who + hand)


class SceneSurfaces:
    def __init__(self, items):
        self.parts = list(items)
        self.lo = np.array([g.lo for _, g in self.parts])
        self.hi = np.array([g.hi for _, g in self.parts])

    def overlap(self, v):
        # Each broad-phase rejection uses this frame's full evaluated mesh bounds.
        candidates = np.flatnonzero(((v.hi >= self.lo) & (v.lo <= self.hi)).all(axis=1))
        for i in candidates:
            label, g = self.parts[i]
            if n := v.overlaps(g):
                yield label, n


def fall_contacts(plate, items):
    """Count intersecting pairs of objects, skipping parts of the same note."""
    board = SceneSurfaces(plate)
    leaves = SceneSurfaces(items)
    on_board = between = 0
    for index, g in items:
        on_board += sum(1 for _ in board.overlap(g))
        # Test higher-numbered cards only; each includes its own ink.
        candidates = np.flatnonzero(((g.hi >= leaves.lo) & (g.lo <= leaves.hi)).all(axis=1))
        for j in candidates:
            other, h = items[j]
            if other > index and g.overlaps(h):
                between += 1
    return [on_board, between]


def scene(work, old):
    import bpy, launch
    from studio import clear
    from sweep_nearby import DeformedTriangles
    from inspect_fives import Surface
    import sweep_audit as audit

    s = clear()
    launch.board((0.0, 1.75, 1.394), True)
    props = launch.Notes()
    if not old:
        cast = {t.who: t for t in audit.takes(work, "20")}
        for t in cast.values():
            audit.stage.prepare(t, work)
        paper.mount(s, props, cast)
    fixed = [
        o
        for o in s.objects
        if o.type == "MESH" and o.name.startswith(("Whiteboard |", "Progress bar |"))
    ]
    if len(fixed) != PANEL or len(props.items) != paper.COUNT:
        raise ValueError("Check the board, magnets and paper")
    s.frame_end = paper.N
    graph = bpy.context.evaluated_depsgraph_get()

    def surface(o):
        return Surface(o, DeformedTriangles(), graph)

    plate = [(o.name, surface(o)) for o in fixed]
    enamel = next(v.vertices for label, v in plate if label.startswith("Whiteboard | Enamel"))
    # The marker on the tray shares the material of the writing face.
    front = enamel[enamel[:, 2] > 0.78, 1].min()
    if abs(front - (paper.BASE if old else paper.FACE)) > 1e-6:
        raise ValueError(("Check enamel", old, front))
    contacts = []
    coverage = []
    result = []
    for i in range(1, paper.N + 1):
        s.frame_set(i)
        props.goto((i - 1) / (paper.N - 1))
        graph = bpy.context.evaluated_depsgraph_get()
        items = [
            (j, surface(o)) for j, (parent, *_) in enumerate(props.items) for o in parent.children
        ]
        if len(items) != ELEMENTS:
            raise ValueError("Check all ink and rolled edges")
        contacts.append(fall_contacts(plate, items))
        rear = max(v.hi[1] for _, v in items)
        coverage.append(round(float(1000 * (front - rear)), 4))
        result.append(SceneSurfaces(plate + items))
    print("NOTES", old, len(result), len(items), min(coverage), flush=True)
    return result, coverage, contacts


def inspect(work, t, sheets):
    import bpy
    from inspect_fives import Surface
    from sweep_probe import prepare
    from sweep_nearby import arm_surfaces

    a = prepare(t, work)
    group = {tag: arm_surfaces(a, tag) for tag in HANDS}
    use = {o for members in group.values() for o, _ in members.values()}
    for ob in a.rig.children:
        if ob.type == "MESH" and ob not in use:
            ob.hide_set(True)
    measured = {
        tag: dict(objects=len(obs), foremost_mm=[], before=[], after=[])
        for tag, obs in group.items()
    }
    for i in range(1, t.F + 1):
        bpy.context.scene.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        for tag, objects in group.items():
            row = measured[tag]
            furthest = -np.inf
            for name, item in objects.items():
                v = Surface(*item, graph)
                furthest = max(furthest, v.hi[1])
                for code, parts in sheets.items():
                    for target, faces in parts[i - 1].overlap(v):
                        row[code].append([i, name, target, faces])
            row["foremost_mm"].append(round(float(furthest) * 1000, 4))
        if i % 32 == 0:
            print("POSE", t.who, i, flush=True)
    for tag, row in measured.items():
        print(
            "ARM",
            t.who,
            tag,
            max(row["foremost_mm"]),
            len(row["before"]),
            len(row["after"]),
            row["after"][:1],
            flush=True,
        )
    return measured


def analyse(work):
    import sweep_audit as audit

    frames = {}
    gaps = {}
    contacts = {}
    for key in ("before", "after"):
        frames[key], gaps[key], contacts[key] = scene(work, key == "before")
    crew = {}
    for t in reversed(list(audit.takes(work, "20"))):
        crew[t.who] = inspect(work, t, frames)
    return dict(
        shot="20",
        notices=paper.geometry(),
        frames=paper.N,
        slips=paper.COUNT,
        parts=ELEMENTS,
        panel=PANEL,
        note_back_to_board_mm=gaps,
        fall_contacts=contacts,
        cast=crew,
        description="For both sets, events are [one-based tick, arm part, panel part or zero-based slip number, intersecting triangle pairs]. Foremost is the largest world Y of the dressed limb, in mm. Each fall_contacts pair counts paper vs set, then paper vs other paper, at one tick.",
    )


def check(data):
    n = LENGTH["20"]
    if (
        data.get("shot") != "20"
        or data["notices"] != paper.geometry()
        or data["frames"] != n
        or data["slips"] != paper.COUNT
        or data["parts"] != ELEMENTS
        or data["panel"] != PANEL
        or set(data["cast"]) != set(paper.CAST)
    ):
        raise ValueError("Need the entire board sequence")
    gaps = data["note_back_to_board_mm"]
    for key in ("before", "after"):
        if len(gaps[key]) != n or not np.isfinite(gaps[key]).all():
            raise ValueError("Check note backs on every frame")
    if min(gaps["after"]) <= 0 or gaps["after"][0] > 0.4:
        raise ValueError("Keep the upper paper edge on the board")
    flight = {}
    for code in ("before", "after"):
        logs = data["fall_contacts"][code]
        if len(logs) != n or any(
            len(pair) != 2 or any(type(v) != int or v < 0 for v in pair) for pair in logs
        ):
            raise ValueError("Check both types of paper collisions on every tick")
        flight[code] = {
            label: sum(pair[p] > 0 for pair in logs) for p, label in enumerate(("board", "other"))
        }
    if not all(flight["before"].values()) or any(flight["after"].values()):
        raise ValueError("Check every slip against its neighbours, the tray, pens and board")
    hits = {"panel": set(), "paper": set()}
    count = 0
    closest = 1e9
    for name, actor in data["cast"].items():
        if set(actor) != set(HANDS):
            raise ValueError((name, "Check both hands"))
        for tag, arm in actor.items():
            heights = arm["foremost_mm"]
            if (
                arm["objects"] != pieces(name, tag)
                or len(heights) != n
                or not np.isfinite(heights).all()
                or arm["after"] != []
            ):
                raise ValueError((name, tag, "Check sleeve and fingers", arm["after"][:1]))
            closest = min(closest, 1000 * paper.FACE - max(heights))
            count += arm["objects"]
            for i, part, obj, size in arm["before"]:
                if type(i) != int or not 1 <= i <= n or not part or type(size) != int or size <= 0:
                    raise ValueError((name, "Invalid control"))
                if type(obj) == int and 0 <= obj < paper.COUNT:
                    key = "paper"
                elif isinstance(obj, str) and obj.startswith(("Whiteboard |", "Progress bar |")):
                    key = "panel"
                else:
                    raise ValueError((name, obj, "Unknown prop"))
                hits[key].add(i)
    if closest <= 0 or 8 not in hits["panel"] or not hits["paper"]:
        raise ValueError("Check the original board reach and the revised stage")
    return dict(
        fall=flight["before"],
        before={k: sorted(v) for k, v in hits.items()},
        nearest_plane_mm=round(closest, 4),
        pairs=n * count * (ELEMENTS + PANEL),
    )


def require(take, data):
    paper.require("20", take["settings"])
    stats = check(data)
    return (
        f"[白板與便條紙](kanpai-sweep-notices.json)在第 20 鏡逐格驗五人的雙臂。"
        f"原試拍有 {len(stats['before']['panel'])} 格碰穿白板、{len(stats['before']['paper'])} 格碰穿紙面或筆畫。"
        f"調整後檢查手臂與道具共 {stats['pairs']:,} 組，沒有再測到相交。"
        f"落紙與白板、支架或白板筆相交的格數從 {stats['fall']['board']} 降到 0，紙張之間從 {stats['fall']['other']} 降到 0。"
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    data = analyse(args.work)
    with args.output.open("x") as f:
        json.dump(data, f, ensure_ascii=False, allow_nan=False)
    print(check(data), flush=True)
