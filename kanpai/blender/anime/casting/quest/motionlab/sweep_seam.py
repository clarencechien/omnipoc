"""Join the lab coat's two actual, posed edges under the row of stitching.

The front and sleeve use different grids and each has its own cloth and
subdivision modifiers. Mark the original sewing line in circular coordinates
so the strip can follow both final contours, without another simulated layer.
"""

import numpy as np

REVISION = "lab coat seam allowance v1"
MARK = "Coat | matching notches"


def notches(ob, ids, angles):
    if len(ids) != len(angles) or MARK in ob.data.attributes:
        raise ValueError("Expected one unmarked sleeve opening")
    tag = ob.data.attributes.new(MARK, "FLOAT_VECTOR", "POINT")
    field = np.zeros((len(ob.data.vertices), 3), "f")
    field[ids] = np.column_stack([np.cos(angles), np.sin(angles), np.ones(len(ids))])
    tag.data.foreach_set("vector", field.ravel())
    ob.data.update()


def rim(ob, graph):
    shell = ob.evaluated_get(graph).data
    n = len(shell.vertices)
    tag = np.empty((n, 3), "f")
    shell.attributes[MARK].data.foreach_get("vector", tag.ravel())
    ids = np.flatnonzero(tag[:, 2] > 0.999)
    if not 66 <= len(ids) <= 1000:
        raise ValueError((ob.name, "Expect two lips", len(ids), n, tag[:, 2].max()))
    angles = np.arctan2(tag[ids, 1], tag[ids, 0])
    # The solidify modifier has two copies of the notches. The original
    # face of the cloth precedes its reverse in the evaluated mesh.
    theta, idx = np.unique(angles, return_index=True)
    if len(theta) < 60 or np.max(np.diff(np.r_[theta, theta[0] + 2 * np.pi])) > 0.17:
        raise ValueError((ob.name, "Damaged sewing contour", len(theta)))
    q = np.empty((n, 3), "f")
    shell.vertices.foreach_get("co", q.ravel())
    return theta, q[ids[idx]]


def seam(first, second):
    """Include every vertex of both contours, joined by common polar angle."""
    angle = np.unique(np.concatenate([first[0], second[0]]))

    def sample(edge):
        theta, xyz = edge
        if np.any(np.diff(theta) <= 0) or xyz.shape != (len(theta), 3):
            raise ValueError("Unordered edge")
        u = np.r_[theta[-1] - 2 * np.pi, theta, theta[0] + 2 * np.pi]
        v = np.vstack([xyz[-1], xyz, xyz[0]])
        return np.column_stack([np.interp(angle, u, x) for x in v.T])

    a, b = sample(first), sample(second)
    return np.concatenate([a, b])


class Tape:
    def __init__(self, actor):
        import bpy

        if (actor.shot, actor.who) != ("15", "Senior"):
            raise ValueError("Check the coat")
        label, path, theta, ids = actor.inset[-1]

        def surface(name):
            (ob,) = [m for m in actor.rig.children if m.name.startswith(name) and not m.hide_render]
            return ob

        self.front = surface(label)
        self.sleeve = surface("Set sleeve.R")
        notches(self.front, ids, theta)
        notches(self.sleeve, np.arange(68), np.linspace(-np.pi, np.pi, 68, endpoint=False))
        points = self.vertices()
        n = len(points) // 2
        faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        data = bpy.data.meshes.new("Armscye | narrow tape")
        data.from_pydata(points.tolist(), [], faces)
        data.materials.append(self.sleeve.data.materials[0])
        data.update()
        self.tape = bpy.data.objects.new("Sleeve insertion | narrow tape", data)
        bpy.context.collection.objects.link(self.tape)
        self.tape.parent = actor.rig
        self.tape.matrix_world = self.sleeve.matrix_world.copy()
        self.tick = None

    def vertices(self):
        import bpy

        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        if not np.allclose(self.sleeve.matrix_world, self.front.matrix_world):
            raise ValueError("Wrong sleeve transform")
        return seam(rim(self.front, graph), rim(self.sleeve, graph))

    def pose(self, tick):
        from shapes import setco

        p = self.vertices()
        d = self.tape.data
        if len(p) != len(d.vertices):
            raise ValueError("Changed seam size")
        setco(d.vertices, p)
        d.update()
        self.tick = tick
        n = len(p) // 2
        self.width = round(float(np.linalg.norm(p[:n] - p[n:], axis=1).max()) * 1000, 4)


def contact(stage, actor, graph, frame):
    """Use the actual arm and the whole allowance at final subdivision."""
    from sweep_contact import tree, mesh

    if stage.seam.tick != frame:
        raise ValueError("Update the sleeve first")
    obj = stage.seam.tape
    inv = np.linalg.inv(np.asarray(obj.evaluated_get(graph).matrix_world))
    q, faces = mesh(obj, graph, inv)
    skin = tree([mesh(actor.surfaces["Arm.R"], graph, inv)])
    hits = len(skin.overlap(tree([(q, faces)])))
    gap = round(1000.0 * min(skin.find_nearest(v)[-1] for v in q), 4)
    return [frame, len(q), stage.seam.width, hits, gap]


def record(work):
    import bpy
    import sweep_stage
    from sweep_render import build
    from sweep_probe import cast_of
    from sequence import compact_pages

    compact_pages(14)
    stage = build(work, "15")
    rows = []
    try:
        actor = cast_of(stage)["Senior"]
        for frame in range(1, 117):
            stage.goto(frame, (frame - 1.0) / 115.0)
            bpy.context.view_layer.update()
            row = contact(stage, actor, bpy.context.evaluated_depsgraph_get(), frame)
            print("SEAM", *row, flush=True)
            rows.append(row)
    finally:
        stage.close()
    return dict(shot="15", who="Senior", revision=REVISION, fields=FIELDS, rows=rows)


FIELDS = ["tick", "vertices", "width_mm", "arm_pairs", "nearest_vertex_mm"]


def check(data):
    if (data["shot"], data["who"], data["revision"], data["fields"]) != (
        "15",
        "Senior",
        REVISION,
        FIELDS,
    ):
        raise ValueError("Confirm the coat and performer")
    rows = data["rows"]
    if [r[0] for r in rows] != list(range(1, 117)):
        raise ValueError("Include the inserted shots")
    for tick, vertices, width, hits, gap in rows:
        if not (
            vertices == rows[0][1]
            and vertices > 200
            and 0.0 < width < 9.0
            and hits == 0
            and 0.0 < gap < 100.0
        ):
            raise ValueError((tick, "Check the allowance against the right arm"))
    return min(r[-1] for r in rows)


def require(take, data, sight):
    gap = check(data)
    if not take["settings"] or any(
        p.get("reaction", {}).get("binding") != REVISION for p in take["settings"]
    ):
        raise ValueError("Finish the sleeve in every batch")
    if any(abs(row[-1] - data["rows"][row[0] - 1][2]) > 0.001 for row in sight["rows"]):
        raise ValueError("Check garment continuity in the two-shot")
    return (
        f"[右肩接縫](kanpai-sweep-seam.json)和醫師右臂逐格檢查 116 次，"
        f"沒有測到三角形交叉。接縫頂點到手臂表面的最小距離為 {gap:.3f} 毫米。"
    )


if __name__ == "__main__":
    from pathlib import Path
    import argparse, json, sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    opts = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    data = record(opts.work)
    opts.out.write_text(json.dumps(data, indent=1) + "\n")
    print("ARM", check(data))
