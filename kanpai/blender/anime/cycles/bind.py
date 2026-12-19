"""Evaluate rig changes, solve panel contacts and bake correctives before skinning."""

import sys, ctypes as C, time, json
from pathlib import Path
import bpy, numpy as np

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parent / "hero"), str(D.parent / "reel"), str(D.parent)]
from rigging import performance, redirects, unit
from stagecraft import lamps, wardrobe, configure, name
from dynamics3d import world, local


def bind_skin(o, x, matrices):
    # Pull the simulated vertices back through the very same linear blend
    # that Blender will use for live armature deformation.
    rig = o.parent
    weights = np.zeros((len(o.data.vertices), len(o.vertex_groups)))
    for v in o.data.vertices:
        for g in v.groups:
            weights[v.index, g.group] = g.weight
    assert np.allclose(weights.sum(1), 1)
    mats = np.stack([matrices[rig, g.name] for g in o.vertex_groups], axis=1)
    blend = np.einsum("vk,fkij->fvij", weights, mats)
    res = np.linalg.solve(blend[:, :, :3, :3], (x - blend[:, :, :3, 3])[..., None])[..., 0]
    mod = next((m for m in o.modifiers if m.type == "ARMATURE"), None)
    if not mod:
        mod = o.modifiers.new("Inner skin", "ARMATURE")
    mod.object = rig
    mod.show_render = mod.show_viewport = True
    mod.use_deform_preserve_volume = False
    return res


def project(s, lib, shift, rigs):
    obs = []
    pieces = {}
    weights = []
    tris = []
    edges = []
    part = []
    for rig in rigs:
        for o in s.objects[rig.name.split(".")[1]].children_recursive:
            if o.type != "MESH":
                continue
            tag = name(o).removeprefix("Lining ")
            if "under" not in o and (o.hide_render or o.get("preview_only")):
                continue
            if tag not in [
                "Wool",
                "Trouser",
                "Tailoring",
                "Lapel",
                "Silk",
                "Shirt collar",
                "Cashmere",
            ]:
                continue
            if o.get("under"):
                o.hide_set(False)
            m = o.data
            n = len(m.vertices)
            first = len(weights)
            pieces[o] = slice(first, first + n)
            obs.append(o)
            tri = np.empty((len(m.loop_triangles), 3), "i")
            m.loop_triangles.foreach_get("vertices", tri.ravel())
            tris.extend(tri + first)
            ed = np.empty((len(m.edges), 2), "i")
            m.edges.foreach_get("vertices", ed.ravel())
            edges.extend(ed + first)
            w = np.ones(n)
            if tag in ("Wool", "Trouser"):
                w[:18] = w[-18:] = 0
            elif tag == "Tailoring":
                for sleeve in rig.children:
                    if "seam_indices" in sleeve:
                        w[list(sleeve["seam_indices"])] = 0
            elif tag == "Cashmere":
                w[:7] = w[-7:] = 0
            elif tag == "Lapel":
                w *= 0.32
            else:
                w *= 0.18
            if not m.shape_keys:
                w *= 0
            part.extend([len(obs)] * n)
            weights.extend(w)
    n = len(weights)
    frames = s.frame_end
    tri = np.array(tris, "i")
    edge = np.array(edges, "i")
    w = np.array(weights, "f")
    part = np.array(part, "i")
    pairs = np.full(n, -1, "i")
    for o, j in pieces.items():
        if "under" in o:
            a = pieces[s.objects[o["under"]]]
            pairs[a] = np.arange(j.start, j.stop)
    data = np.empty((frames, n, 3), "f")
    mx = {o: np.empty((frames, 4, 4)) for o in obs}
    skin = {
        (o.parent, g.name): np.empty((frames, 4, 4))
        for o in obs
        if o.parent.type == "ARMATURE"
        for g in o.vertex_groups
    }
    for i in range(frames):
        s.frame_set(i + 1)
        dg = bpy.context.evaluated_depsgraph_get()
        for o, j in pieces.items():
            mx[o][i] = o.matrix_world
            o.evaluated_get(dg).data.vertices.foreach_get("co", data[i, j].ravel())
        for (rig, key), seq in skin.items():
            seq[i] = rig.pose.bones[key].matrix @ rig.data.bones[key].matrix_local.inverted()
    axis = np.zeros_like(data)
    for o, j in pieces.items():
        x = data[:, j]
        if o.parent.type == "ARMATURE" and o.vertex_groups:
            # Use the original joint influence profile to transport both
            # layers together, pinning the armhole and cuff rings.
            delta = shift[o.parent, o.vertex_groups[1].name]
            weight = np.array(
                [next((g.weight for g in v.groups if g.group == 1), 0) for v in o.data.vertices]
            )
            weight[:18] = weight[-18:] = 0
            x += delta[:, None, :] * weight[None, :, None]
        x[:] = world(x, mx[o])
        if pairs[j.start] >= 0:
            ring = x.reshape(frames, -1, 28 if name(o) == "Tailoring" else 18, 3)
            axis[:, j] = unit(ring - ring.mean(2, keepdims=True)).reshape(x.shape)
    stats = np.zeros(6, "d")

    def ptr(x):
        assert x.flags.c_contiguous
        return C.c_void_p(x.ctypes.data)

    lib.cloth.restype = None
    for i in range(frames):
        lib.cloth(
            n,
            ptr(data[i]),
            ptr(w),
            ptr(part),
            len(tri),
            ptr(tri),
            len(edge),
            ptr(edge),
            ptr(pairs),
            ptr(axis[i]),
            ptr(stats),
        )
        if i % 40 == 0:
            print("CONTACT", s.name, i, n, stats, flush=True)
    assert np.isfinite(data).all()
    for o, j in pieces.items():
        if not o.data.shape_keys:
            continue
        x = local(data[:, j], mx[o])
        o.shape_key_clear()
        if o.parent.type == "ARMATURE" and o.vertex_groups:
            x = bind_skin(o, x, skin)
        for i, pts in enumerate(x):
            key = o.shape_key_add(name=f"Panel {i+1:03}", from_mix=False)
            o.data.shape_keys.use_relative = False
            key.interpolation = "KEY_LINEAR"
            key.data.foreach_set("co", np.ascontiguousarray(pts, "f").ravel())
            o.data.shape_keys.eval_time = key.frame
            o.data.shape_keys.keyframe_insert("eval_time", frame=i + 1)
        if "under" in o:
            o.hide_set(True)
    return dict(
        pieces=len(obs), vertices=n, triangles=len(tri), edges=len(edge), contacts=stats.tolist()
    )


def make(root, cut):
    bpy.ops.wm.open_mainfile(
        filepath=str(D.parent / "reel" / "shots" / (cut + ".blend")), load_ui=False
    )
    s = bpy.context.scene
    rigs = [o for o in s.objects if o.type == "ARMATURE"]
    start = time.monotonic()
    shift = redirects(s, rigs)
    print("JOINT", cut, round(time.monotonic() - start, 1), flush=True)
    performance(s, rigs)
    print("PERFORM", cut, round(time.monotonic() - start, 1), flush=True)
    result = project(s, C.CDLL(str((root / "contact.so").resolve())), shift, rigs)
    print("BAKED", cut, round(time.monotonic() - start, 1), flush=True)
    (root / (cut + ".json")).write_text(json.dumps(result, indent=2))
    wardrobe(s)
    lamps(s)
    configure(s, 640, 4)
    s.frame_set(1)
    s["timing"] = (
        "Live body armatures + panel correctives. Use cycles/take.py for final individual hair and camera cuts."
    )
    bpy.context.preferences.filepaths.save_version = 0
    (root / "shots").mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(
        filepath=str((root / "shots" / (cut + ".blend")).resolve()), compress=True
    )
    print("RIGGED", cut, round(time.monotonic() - start, 1), flush=True)


if __name__ == "__main__":
    out, *cuts = sys.argv[sys.argv.index("--") + 1 :]
    for cut in cuts:
        make(Path(out), cut)
