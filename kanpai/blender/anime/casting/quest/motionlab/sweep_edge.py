"""Section through the actual belt loop at the table, at the 25 Hz edit clock.

Run with Blender and WORK OUT.json to record both meshes at the same X.
Run with Python and OUT.json OUT.png to typeset the measured two-panel plate.
"""

import argparse
from functools import partial
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in [M, M.parent, M.parents[1], M.parents[1] / "study"]]
import sweep_table as table

TICK = 62
SHOT = "11"
TARGET = "Keeper | Senior.004"


def section(vertices, triangles, x):
    """Cut triangles at X = x, returning segments in the world's YZ plane."""
    v = vertices[triangles]
    right = v[:, :, 0] > x
    keep = np.any(right, axis=1) & ~np.all(right, axis=1)
    v, right = v[keep], right[keep]
    ends = np.roll(v, -1, axis=1)
    cross = right != np.roll(right, -1, axis=1)
    start, delta = v[cross], ends[cross] - v[cross]
    t = (x - start[:, :1]) / delta[:, :1]
    points = (start[:, 1:] + t * delta[:, 1:]).reshape(-1, 2, 2)
    return points[np.linalg.norm(points[:, 0] - points[:, 1], axis=1) > 1e-9]


def layer(name):
    if name.startswith(("Keeper |", "Leather belt", "Buckle", "Bar tack", "Saddle stitch")):
        return "belt"
    key = name.removeprefix("Lining | ")
    for group, prefixes in (
        ("shirt", ("Placket", "Shirt front", "Button stand")),
        ("coat", ("Coat forepart", "Pocket flap")),
        ("lap", ("Trouser fronts",)),
    ):
        if key.startswith(prefixes):
            return group


def sample(work, *, cut=None):
    import bpy
    from score import LENGTH
    from sweep_lap import scan, pieces
    from sweep_probe import takes, prepare, clearance, table_tree
    from sweep_sections import source_time

    before = cut is None
    t = next(t for t in takes(work, SHOT) if t.who == "Senior")
    with patch.object(table, "group", partial(table.group, pre_lift=before)):
        actor = prepare(t, work)
    now = source_time(TICK, t.F, LENGTH[SHOT])
    bpy.context.scene.frame_set(int(now), subframe=now - int(now))
    graph = bpy.context.evaluated_depsgraph_get()
    bench, side = table.surface(t)
    if bench != table.PUB_TABLE or side != 1:
        raise ValueError("Verify the Senior seat and table")
    near = list(clearance(actor, graph, bench, table_tree(bench)))
    hits = [r for r in near if r[3] or r[4]]
    if before != bool(hits) or scan(*pieces(actor), graph):
        raise ValueError(("Check table and lap", before, hits))
    if before and not any(r[0] == TARGET for r in hits):
        raise ValueError("The belt loop does not meet this edge")
    meshes = []
    for obj in actor.rig.children:
        if obj.type != "MESH" or obj.hide_render or not (tag := layer(obj.name)):
            continue
        evaluated = obj.evaluated_get(graph)
        matrix = np.asarray(evaluated.matrix_world)
        data = evaluated.data
        v = np.empty((len(data.vertices), 3), "f")
        data.vertices.foreach_get("co", v.ravel())
        v = v @ matrix[:3, :3].T + matrix[:3, 3]
        if before and obj.name == TARGET:
            lower = np.array([bench.left, bench.low, bench.base])
            upper = np.array([bench.right, bench.high, bench.top])
            d = np.maximum(v - upper, lower - v).max(axis=1)
            cut = float(v[d.argmin(), 0])
        meshes.append((tag, v, data))
    if cut is None:
        raise ValueError("No keeper")
    layers = {}
    for tag, v, data in meshes:
        if not len(v) or not v[:, 0].min() <= cut <= v[:, 0].max():
            continue
        faces = np.empty((len(data.loop_triangles), 3), np.int32)
        data.loop_triangles.foreach_get("vertices", faces.ravel())
        yz = section(v, faces, cut)
        mm = 1000 * (yz - [bench.high, bench.base])
        keep = np.all(mm.max(axis=1) >= [-130, -85], axis=1) & np.all(
            mm.min(axis=1) <= [160, 135], axis=1
        )
        if keep.any():
            layers.setdefault(tag, []).extend(mm[keep].round(3).tolist())
    if not {"belt", "shirt"}.issubset(layers):
        raise ValueError(("Check section", sorted(layers)))
    return dict(
        x=cut,
        layers=layers,
        at=now,
        closest_mm=min(mm for _, zone, mm, *_ in near if zone),
        hits=hits,
    )


def measure(work):
    from sequence import compact_pages

    compact_pages(14)
    old = sample(work)
    new = sample(work, cut=old["x"])
    return dict(shot=SHOT, tick=TICK, table=list(table.PUB_TABLE), before=old, after=new)


def record():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("out", type=Path)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    data = measure(a.work)
    with a.out.open("x") as f:
        json.dump(data, f, separators=(",", ":"))
    for k in ("before", "after"):
        r = data[k]
        print(k, r["x"], r["closest_mm"], {n: len(v) for n, v in r["layers"].items()})


def verify(data):
    old, new = data["before"], data["after"]
    if (data["shot"], data["tick"], data["table"]) != (SHOT, TICK, list(table.PUB_TABLE)):
        raise ValueError("Unrecognised section")
    if (old["x"], old["at"]) != (new["x"], new["at"]):
        raise ValueError("Use one section plane and one instant")
    if not old["hits"] or new["hits"] or not old["closest_mm"] < 0 < new["closest_mm"]:
        raise ValueError("Review the revised costume")
    # This spans the loop and strap at this plane, not an inferred fabric thickness.
    band = np.asarray(new["layers"]["belt"]).reshape(-1, 2)
    spread = float(np.ptp(band[:, 0]))
    if spread < 2 or np.any(band[:, 0] < 0):
        raise ValueError("Inspect the compression of the belt and its loop")
    return spread


def chart(source, destination):
    import subprocess
    from matplotlib.figure import Figure
    from matplotlib.collections import LineCollection
    from matplotlib.patches import Rectangle
    from matplotlib.font_manager import FontProperties
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    data = json.loads(source.read_bytes())
    verify(data)

    def face(weight):
        path = subprocess.check_output(
            ["fc-match", "-f", "%{file}", "Noto Sans CJK TC:style=" + weight], text=True
        )
        return FontProperties(fname=path)

    regular, bold = face("Regular"), face("Bold")
    paper = "#111A27"
    ink, muted = "#F5F8FD", "#ACBFD3"
    hues = {"coat": "#5CDCB8", "shirt": "#87BFFF", "belt": "#FFAC53", "lap": "#C1A1FB"}
    figure = Figure(figsize=(14, 9.4), dpi=136, facecolor=paper)
    FigureCanvasAgg(figure)

    def text(x, y, txt, size=14, tone=ink, heavy=False, align="left"):
        figure.text(
            x,
            y,
            txt,
            fontproperties=bold if heavy else regular,
            fontsize=size,
            va="center",
            ha=align,
            color=tone,
        )

    text(0.041, 0.938, "前傾碰杯時，腰帶怎麼穿過桌沿？", 24, heavy=True)
    text(0.959, 0.941, "第 11 鏡    /    第 62 格    /    前輩", 14, muted, True, "right")
    text(
        0.042,
        0.875,
        "在同一個腰帶環切開兩次試衣的網格。圖左朝桌子，圖右朝身體，兩張圖的比例相同。",
        14,
        muted,
    )
    for index, (key, desc) in enumerate(
        [("before", "先避桌沿，再抬高衣料"), ("after", "先抬高衣料，再避桌沿")]
    ):
        d = data[key]
        left = 0.041 + index * 0.479
        color = ["#FF978C", "#5CDCB8"][index]
        text(left, 0.795, ["初拍", "修正"][index], 13, color, True)
        text(left + 0.056, 0.795, desc, 16, ink, True)
        ax = figure.add_axes([left, 0.283, 0.44, 0.458])
        ax.set_xlim(-90, 66)
        ax.set_ylim(-35, 74)
        ax.set_aspect("equal", adjustable="box")
        ax.set_facecolor("#18273A")
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)
        for y in range(-30, 71, 10):
            ax.axhline(y, color="#26384c", lw=0.7, zorder=0)
        for x in range(-80, 61, 10):
            ax.axvline(x, color="#26384c", lw=0.7, zorder=0)
        ax.add_patch(Rectangle((-92, 0), 92, 60, facecolor="#425368", edgecolor="#8DA1B6", lw=1.2))
        ax.text(-84, 48, "桌板", fontsize=13, fontproperties=bold, color=ink)
        ax.text(-84, 40, "60 mm", fontsize=11, fontproperties=regular, color="#D6E1ED")
        for tag in ["lap", "coat", "shirt", "belt"]:
            lines = d["layers"][tag]
            ax.add_collection(
                LineCollection(lines, color=hues[tag], linewidth=1.25, capstyle="round", zorder=5)
            )
        ax.plot([35, 55], [-24, -24], color=muted, lw=1.4)
        for x in (35, 55):
            ax.plot([x, x], [-25, -23], color=muted, lw=1.4)
        ax.text(45, -21, "20 mm", fontsize=10, fontproperties=regular, ha="center", color=muted)
        value = d["closest_mm"]
        desc = ("最深穿入" if value < 0 else "最小淨距") + f"   {abs(value):.2f} mm"
        text(left, 0.232, desc, 16, color, True)
    for i, (tag, label) in enumerate(zip(hues, ("西裝前片", "襯衫", "腰帶和扣環", "長褲"))):
        x = 0.043 + i * 0.166
        figure.add_artist(
            Rectangle((x, 0.151), 0.017, 0.005, transform=figure.transFigure, color=hues[tag])
        )
        text(x + 0.025, 0.155, label, 13)
    text(
        0.959, 0.155, f'剖面位置   X = {data["after"]["x"]*1000:.2f} mm', 12, muted, False, "right"
    )
    text(
        0.042,
        0.072,
        "數值取自前輩整件服裝的頂點，沿桌板三軸計算。另查三角面有沒有切過桌板，圖中只顯示腰部的一個切面。",
        12,
        muted,
    )
    with destination.open("xb") as f:
        figure.savefig(f, format="png", facecolor=paper, dpi=figure.dpi)


if __name__ == "__main__":
    if "--" in sys.argv:
        record()
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("source", type=Path)
        parser.add_argument("destination", type=Path)
        a = parser.parse_args()
        chart(a.source, a.destination)
