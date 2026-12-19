"""Maintain keyboard targets after wrist posing. Drape the chef's apron over moving legs."""

from math import sin, cos
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np
import bpy


def office(s):
    hands = []
    for who in ("Lead", "Junior", "Senior"):
        for k in (".R", ".L"):
            parent = s.objects[who + ".Hand" + k]
            palm = next(o for o in parent.children if o.name.startswith("Palm roll"))
            for knuckle in palm.children:
                if not knuckle.name.startswith("Knuckle"):
                    continue
                mid = next(o for o in knuckle.children if o.name.startswith("Finger joint"))
                last = next(o for o in mid.children if o.name.startswith("Finger joint"))
                digit = next(o for o in last.children if o.name.startswith("Digit"))
                tip = digit.location.z + digit.dimensions.z * 0.5
                hands.append((palm, knuckle, mid, last, tip))
    before = []
    after = []
    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        for palm, base, mid, last, tip in hands:
            # Match the old fingertip's vertical trajectory including its strike.
            pitch = base.rotation_euler.x / 0.59
            spread = Matrix.Rotation(base.rotation_euler.y, 4, "Y")
            original = palm.parent.matrix_world @ palm.rotation_euler.to_matrix().to_4x4()

            def z(m, theta):
                row = (m @ spread)[2]
                return (m @ base.location).z + sum(
                    d * (row[2] * cos(theta * r) - row[1] * sin(theta * r))
                    for d, r in [(mid.location.z, 0.59), (last.location.z, 1.59), (tip, 2.27)]
                )

            target = z(original, pitch)
            m = palm.matrix_world
            before.append(abs(z(m, pitch) - target))
            low, high = -0.36, 0.83
            for _ in range(16):
                a = (low + high) / 2
                if z(m, a) > target:
                    low = a
                else:
                    high = a
            after.append(abs(z(m, a) - target))
            for b, mul in zip((base, mid, last), (0.59, 1, 0.68)):
                b.rotation_euler.x = a * mul
                b.keyframe_insert("rotation_euler", index=0, frame=f)
    print(
        "TIPS",
        len(before),
        "height errors mm before/after",
        np.array([[np.mean(x), max(x)] for x in (before, after)]) * 1000,
        flush=True,
    )


def drape(s):
    spine = s.objects["Host.Spine"]
    panel = next(o for o in spine.children if o.name.startswith("Fold") and o.dimensions.z > 0.30)
    coat = next(o for o in spine.children if o.name.startswith("Tailoring"))
    pants = [o for o in s.objects["Rig.Host"].children if o.name.startswith("Trouser")]
    surfaces = [coat] + pants
    m = bpy.data.meshes.new("Apron")
    cols, rows = 23, 22
    u, t = np.meshgrid(np.linspace(-1, 1, cols), np.linspace(0, 1, rows))
    x = u * (0.17 + 0.013 * t)
    z = 0.045 - 0.343 * t - 0.004 * t**2 * np.cos(8 * u)
    verts = np.stack([x, -0.151 - 0.027 * t - 0.006 * np.cos(13 * u) * t, z], axis=-1)
    ids = np.arange(rows * cols).reshape(rows, cols)
    faces = np.stack([ids[:-1, :-1], ids[1:, :-1], ids[1:, 1:], ids[:-1, 1:]], axis=-1).reshape(
        -1, 4
    )
    m.from_pydata(verts.reshape(-1, 3).tolist(), [], faces.tolist())
    m.materials.append(panel.active_material)
    m.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    m.update()
    panel.data = m
    panel.name = "Apron"
    previous = verts.copy()
    velocity = np.zeros_like(previous)
    maxhits = 0
    fc = {o: [p.vertices[:] for p in o.data.polygons] for o in surfaces}
    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        trees = []
        for o in surfaces:
            matrix = spine.matrix_world.inverted() @ o.matrix_world
            points = [matrix @ v.co for v in o.evaluated_get(dg).data.vertices]
            trees.append(BVHTree.FromPolygons(points, fc[o]))
        goal = verts.copy()
        goal[:, :, 1] -= 0.017 * t + 0.006 * t * sin(0.16 * f)
        p = previous + 0.72 * velocity + 0.21 * (goal - previous)
        limit = np.full(x.shape, 1.0)
        for j, (vx, _, vz) in enumerate(p.reshape(-1, 3)):
            for tree in trees:
                hit = tree.ray_cast(Vector((vx, -0.65, vz)), Vector((0, 1, 0)))[0]
                if hit is not None:
                    limit.flat[j] = min(limit.flat[j], hit.y - 0.018)
        # Dilate the front depth at the pant silhouette before relaxing folds.
        padded = np.pad(limit, 1, mode="edge")
        limit = np.minimum.reduce(
            [padded[j : j + rows, i : i + cols] for j in range(3) for i in range(3)]
        )
        y = p[:, :, 1]
        for _ in range(15):
            pad = np.pad(y, 1, mode="edge")
            avg = (pad[1:-1, 2:] + pad[1:-1, :-2] + pad[2:, 1:-1] + pad[:-2, 1:-1]) * 0.25
            y[:] = np.minimum(limit, 0.62 * avg + 0.38 * y)
            y[0] = np.minimum(limit[0], -0.152)
        cloth = BVHTree.FromPolygons(p.reshape(-1, 3), faces.tolist())
        maxhits = max(maxhits, sum(len(cloth.overlap(tree)) for tree in trees))
        velocity = p - previous
        previous = p
        block = panel.shape_key_add(name=f"Drape {f:03}", from_mix=False)
        m.shape_keys.use_relative = False
        block.interpolation = "KEY_LINEAR"
        block.data.foreach_set("co", p.astype("f").ravel())
        m.shape_keys.eval_time = block.frame
        m.shape_keys.keyframe_insert("eval_time", frame=f)
    print("APRON maximum triangle hits", maxhits, flush=True)


def finish(s):
    if s.get("final_fit"):
        return
    if s.name == "19":
        office(s)
    if s.name == "28d":
        drape(s)
    s["final_fit"] = True
    s.frame_set(1)
