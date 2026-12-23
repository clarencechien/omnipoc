"""Pressure correctives on actual Catmull–Clark hands. CPU bake, one actor at a time.

Bind-space volume, nail beds and pigmentation are separate from the deforming
post contact. The latter is attached after the armature and subdivision.
"""

import argparse, hashlib, json, sys
from pathlib import Path
import bpy
import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

from izakaya_motion import take, MOTIF
from actor import Actor
from performer import bake
from handpose import sizes, post_size
from deform import cache
from joints import length, dot, unit, smooth
from shapes import col, gauss, mix, setv
from studio import clear

COORDINATE = "Material key | palm"
NAMES = ("palm", "thumb", "index", "middle", "ring", "little")


def weights(ob, mesh):
    names = [g.name for g in ob.vertex_groups]
    indices = [int(name.split(".")[1]) if name.startswith("Finger.") else 0 for name in names]
    result = np.zeros((len(mesh.vertices), 6))
    distal = np.zeros(len(result))
    for i, v in enumerate(mesh.vertices):
        for group in v.groups:
            j = indices[group.group]
            result[i, j] += group.weight
            if j and names[group.group].split(".")[2] == "3":
                distal[i] += group.weight
    return result, distal


def read(mesh, key="co"):
    points = np.empty((len(mesh.vertices), 3), "f")
    mesh.vertices.foreach_get(key, points.ravel())
    return points.astype(float)


def put_coords(mesh, q):
    attr = mesh.attributes.new(COORDINATE, "FLOAT_VECTOR", "POINT")
    attr.data.foreach_set("vector", np.ascontiguousarray(q, "f").ravel())


def get_coords(mesh):
    q = np.empty((len(mesh.vertices), 3), "f")
    mesh.attributes[COORDINATE].data.foreach_get("vector", q.ravel())
    return q


def volume(actor, t):
    """Shape the heel of the hand, finger cushions, dorsal knuckles and wrist."""
    scale = sizes(actor.who)
    shader = actor.skin.node_tree.nodes.get("Principled BSDF")
    setv(shader, Subsurface_Weight=0.155, Subsurface_Scale=0.00273, Roughness=0.52)
    for side, s in ((".R", -1), (".L", 1)):
        ob = actor.surfaces["Arm" + side]
        mesh = ob.data
        if side in t.props:
            # Blender can partition the edge midpoints of the limit mesh
            # differently at -t 1 and -t 4. Three independent scalar
            # attributes interpolated by the same subdivision stencil give
            # each point a stable material coordinate across both layouts.
            labels = np.random.default_rng(726913).uniform(-1.0, 1.0, size=(len(mesh.vertices), 3))
            put_coords(mesh, labels)
        xyz = read(mesh)
        normal = read(mesh, "normal")
        w, end = weights(ob, mesh)
        finger = w[:, 1:].sum(1)
        wrist = t.rest["Wrist" + side][0]
        heads = np.array([t.rest[f"Finger.{i}.1" + side][0] for i in range(2, 6)])
        u = unit(heads.mean(0) - wrist)
        x = unit(np.cross(u, heads[0] - heads[-1])) * s
        v = unit(np.cross(x, u)) * s
        # Dorsal side is the original +X side of a left hand in bind.
        if x[0] * s < 0:
            x = -x
        q = (xyz - wrist) * 1000 / scale
        along, width = q @ u, q @ v
        out = normal @ x
        palm = w[:, 0]
        low = smooth((along + 24) / 36)
        thenar = gauss(along - 46, 31) * gauss(width - 18, 22)
        heel = gauss(along - 29, 29) * gauss(width + 17, 18)
        # Blend the distal radius into the hand rather than pinching the
        # narrowest loop of the wrist. Fade before reaching a rolled cuff.
        radius = 1.93 if not actor.male else (1.34 if actor.suit else 1.87)
        radius *= 0.91 if actor.senior else 1.0
        carpal = palm * radius * gauss(along - 5, 21) * smooth((along + 31) / 24)
        pad = palm * low * (0.72 + 1.36 * thenar + 1.16 * heel) * smooth((0.68 - out) / 1.18)
        dorsal = palm * gauss(along - 56, 32) * smooth((out + 0.14) / 0.98) * 1.26
        peaks = sum(gauss(length(xyz - c) * 1000 / scale, 16.1) for c in heads)
        knuckle = peaks * smooth((out + 0.27) / 1.1) * 1.31
        # The dorsal silhouette narrows towards the extensor retinaculum.
        # Taper four pairs of extensor ridges from the knuckles toward
        # the wrist, with a soft groove beside each tendon.
        reach = (heads - wrist) * 1000 / scale
        tips = reach @ v
        fan = 0.47 + 0.53 * smooth((along - 4) / 77.0)
        spacing = width[:, None] - tips[None, :] * fan[:, None]
        tendon = np.max(gauss(spacing, 5.72), axis=1)
        group = smooth((out + 0.14) / 0.98) * gauss(along - 56, 32) * palm
        crest = (tendon - 0.18) * group * (1.45 if actor.male else 1.03)
        # Offset the radial and ulnar landmarks. Smooth the transition to
        # the forearm outside the close-fitting shirt cuff.
        carpal += palm * (
            1.19 * gauss(width + 23, 11) * gauss(along + 4, 12)
            + 1.01 * gauss(width - 25, 14) * gauss(along - 8, 17)
        )
        if not actor.suit:
            carpal += palm * gauss(along + 25, 37) * (0.58 if actor.host else 1.29)
        # The set of rotators at each interphalangeal joint has distinct
        # volume and colour. Do not run a single swelling up the digit.
        joints = [t.rest[f"Finger.{i}.{k}" + side][0] for i in range(1, 6) for k in (2, 3)]
        distance = np.min([length(xyz - c) * 1000 / scale for c in joints], axis=0)
        fold = finger * gauss(distance - 8.2, 4.63) * smooth((out + 0.18) / 0.9)
        knuckle += fold * 0.75
        # Preserve the hard nail plate. Most of the added mass belongs on
        # the palmar side of each finger, tapering before the interdigital web.
        thumb = w[:, 1]
        layer = finger * (0.78 + 0.43 * thumb) * (1 - 0.61 * np.abs(normal @ v)) * (1 - 0.54 * end)
        amount = (carpal + pad + dorsal + knuckle + layer + crest) * scale
        amount *= 1.0 - smooth((end - 0.22) / 0.62) * smooth((out + 0.38) / 0.73)
        disp = normal * (0.001 * amount)[:, None]
        mesh.vertices.foreach_set("co", np.asarray(xyz + disp, "f").ravel())
        mesh.update()
        # Warm the fold and knuckle beds. A very small desaturation along
        # the heel keeps its highlight distinct in the warm tavern light.
        rgb = np.empty((len(xyz), 4), "f")
        pigment = mesh.color_attributes["Pigment"].data
        pigment.foreach_get("color", rgb.ravel())
        tint = np.minimum(
            0.46,
            0.218 * peaks + 0.167 * finger + 0.106 * heel + 0.062 * gauss(along, 19) + 0.217 * fold,
        )
        rgb[:, :3] = mix(rgb[:, :3] * [0.954, 0.935, 0.905], col("d5745f"), tint)
        shadow = (0.7 - tendon) * group
        rgb[:, :3] *= 1 - 0.125 * shadow[:, None]
        pigment.foreach_set("color", rgb.ravel())


def edges(mesh):
    triangles = np.empty((len(mesh.loop_triangles), 3), dtype="i")
    mesh.loop_triangles.foreach_get("vertices", triangles.ravel())
    a = np.vstack([triangles[:, [i, (i + 1) % 3]] for i in range(3)])
    return np.unique(np.sort(a, axis=1), axis=0)


def post_radius(a, tag, graph):
    handle = next(c for c in a.drinks[tag].children if c.name.startswith("Tankard | handle"))
    pts = read(handle.evaluated_get(graph).data) * 1000
    _, h, _ = post_size(a.who)
    tube = length(pts[abs(pts[:, 2]) < h - 21, :2])
    if np.ptp(tube) > 0.01:
        raise ValueError("No cylindrical grip")
    return float(tube.max())


def prepare_contact(q, w, r, links, scale):
    # Use fixed influence patches in grip space. A nearest-vertex choice
    # at every exposure can jump from one side of a crease to the other.
    d = length(q[:, :2]) - r
    group = w.argmax(1)
    seeds = np.array([np.flatnonzero(group == k)[d[group == k].argmin()] for k in range(6)])
    patches = []
    for i, j in enumerate(seeds):
        delta = (q - q[j]) / scale
        sigma = np.array([12.6, 11.4, 9.2, 9.7, 9.2, 8.3])[i]
        near = gauss(length(delta), sigma)
        soft = smooth((w[:, i] - 0.03) / 0.76)
        patches.append(near * (0.15 + 0.85 * soft))
    use = links[np.min(d[links], axis=1) < 9]
    return np.stack(patches), seeds, use


def compress(q, patches, seeds, links, load, r, scale):
    # Work in millimetres. Squeeze the pad to the post and push its
    # displaced flesh outwards on the shoulders of the contact patch.
    xy = q[:, :2]
    dist = length(xy)
    gap = dist - r
    pressure = (0.68 + 0.68 * load) * scale
    support = np.maximum(gap[seeds], 0) + pressure * np.array([0.86, 0.91, 1, 0.99, 0.95, 0.81])
    indentation = np.max(support[:, None] * patches, axis=0)
    fill = (
        0.33
        * scale
        * (0.5 + load)
        * gauss(gap - 4.65, 2.32)
        * np.max(4 * patches * (1 - patches), axis=0)
    )
    change = fill - indentation
    # Prevent chatter and retain a nonzero margin even along triangle
    # chords between contact samples. Check edges, not just vertices.
    line = unit(xy)
    margin = 0.066
    change = np.maximum(change, margin - gap)
    a, b = links.T
    for _ in range(3):
        surface = xy + line * change[:, None]
        da = surface[a]
        ab = surface[b] - da
        u = np.clip(-dot(da, ab) / np.maximum(1e-9, dot(ab, ab)), 0, 1)
        under = r + margin - length(da + ab * u[:, None])
        dirty = under > 0.0002
        if not np.any(dirty):
            break
        needed = np.zeros(len(q))
        for ix in (a, b):
            np.maximum.at(needed, ix[dirty], under[dirty] * 1.05)
        change += needed
    delta = np.zeros_like(q)
    delta[:, :2] = line * change[:, None]
    return delta


def signature(t):
    h = hashlib.sha256()
    (tag,) = t.props
    for k, m in t.D.items():
        if k.endswith(tag):
            h.update(np.asarray(m, "f").tobytes())
    h.update(np.asarray(t.props[tag], "f").tobytes())
    h.update(np.asarray(t.load, "f").tobytes())
    h.update(Path(__file__).read_bytes())
    return h.hexdigest()


def prepare(work, name, dest):
    s = clear()
    s.frame_end = 146
    t = take(work, name)
    a = Actor(name, shot="28d").setup(["skin"])
    volume(a, t)
    bake(a, t, world=False)
    (tag,) = t.props
    ob = a.surfaces["Arm" + tag]
    pose = t.props[tag]
    scale = sizes(name)
    s.frame_set(63)
    graph = bpy.context.evaluated_depsgraph_get()
    mesh = ob.evaluated_get(graph).data
    q = (read(mesh) - pose[62, :3, 3]) @ pose[62, :3, :3] * 1000
    w, _ = weights(ob, mesh)
    coords = get_coords(mesh)
    from mathutils.kdtree import KDTree

    tree = KDTree(len(coords))
    for i, v in enumerate(coords):
        tree.insert(v, i)
    tree.balance()
    separation = min(tree.find_n(v, 2)[1][2] for v in coords)
    if separation < 1.0e-5:
        raise ValueError("Ambiguous contact mapping")
    r = post_radius(a, tag, graph)
    patches, seeds, links = prepare_contact(q, w, r, edges(mesh), scale)
    before, after, areas = [], [], []
    delta = []
    group = w.argmax(1)
    for i in range(t.F):
        s.frame_set(i + 1)
        graph = bpy.context.evaluated_depsgraph_get()
        surface = ob.evaluated_get(graph).data
        if not np.allclose(get_coords(surface), coords, rtol=0, atol=1.0e-6):
            raise ValueError("Subdivision ordering changed during calibration")
        pts = read(surface)
        R = pose[i, :3, :3]
        xyz = (pts - pose[i, :3, 3]) @ R * 1000
        change = compress(xyz, patches, seeds, links, t.load[i], r, scale)
        delta.append(((change @ R.T) * 0.001).astype("f"))
        d = length(xyz[:, :2]) - r
        gap = length((xyz + change)[:, :2]) - r
        before.append([d[group == k].min() for k in range(6)])
        after.append([gap[group == k].min() for k in range(6)])
        areas.append([int(np.sum((group == k) & (gap < 0.45))) for k in range(6)])
    motion = np.stack(delta)
    if not np.isfinite(motion).all():
        raise ValueError(name)
    index = np.flatnonzero(np.max(length(motion), axis=0) > 1e-6)
    dest.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        dest / (name + "-pads.npz"),
        offsets=motion[:, index],
        ids=index,
        coords=coords,
        signature=signature(t),
    )
    summary = dict(
        vertices=len(q),
        moved=len(index),
        r=r,
        before_mm=np.round(np.min(before, axis=0), 3).tolist(),
        worst_mm=np.round(np.max(after, axis=0), 3).tolist(),
        minimum_support=np.min(areas, axis=0).tolist(),
        peak_displacement_mm=round(float(length(motion).max() * 1000), 3),
    )
    print("CONTACT", name, json.dumps(summary), flush=True)
    return summary


def attach(ob, source):
    # Build a lookup from the interpolated material coordinates. This
    # mapping survives arbitrary ordering of post-subdivision vertices.
    tree = bpy.data.node_groups.get("Pressure | contact")
    if tree is None:
        tree = bpy.data.node_groups.new("Pressure | contact", "GeometryNodeTree")
        for name, kind, direction in (
            ("Geometry", "Geometry", "INPUT"),
            ("Sample", "Object", "INPUT"),
            ("Geometry", "Geometry", "OUTPUT"),
        ):
            tree.interface.new_socket(name=name, in_out=direction, socket_type="NodeSocket" + kind)

        def node(kind, x, y):
            n = tree.nodes.new(kind)
            n.location = x, y
            return n

        link = tree.links.new
        inp = node("NodeGroupInput", -770, 245)
        info = node("GeometryNodeObjectInfo", -560, 70)
        info.transform_space = "ORIGINAL"
        val = node("GeometryNodeInputPosition", -560, -175)
        attr = node("GeometryNodeInputNamedAttribute", -1100, -170)
        attr.data_type = "FLOAT_VECTOR"
        attr.inputs["Name"].default_value = COORDINATE
        cloud = node("GeometryNodeSetPosition", -805, -29)
        link(info.outputs["Geometry"], cloud.inputs["Geometry"])
        link(attr.outputs["Attribute"], cloud.inputs["Position"])
        index = node("GeometryNodeSampleNearest", -530, -240)
        index.domain = "POINT"
        link(cloud.outputs["Geometry"], index.inputs["Geometry"])
        link(attr.outputs["Attribute"], index.inputs["Sample Position"])
        sample = node("GeometryNodeSampleIndex", -235, 35)
        sample.data_type = "FLOAT_VECTOR"
        sample.domain = "POINT"
        move = node("GeometryNodeSetPosition", 42, 236)
        out = node("NodeGroupOutput", 285, 235)
        link(inp.outputs["Sample"], info.inputs["Object"])
        link(info.outputs["Geometry"], sample.inputs["Geometry"])
        link(val.outputs["Position"], sample.inputs["Value"])
        link(index.outputs["Index"], sample.inputs["Index"])
        link(inp.outputs["Geometry"], move.inputs["Geometry"])
        link(sample.outputs["Value"], move.inputs["Offset"])
        link(move.outputs[0], out.inputs[0])
    mod = ob.modifiers.new("Volar pads | post contact", "NODES")
    mod.node_group = tree
    sock = next(p for p in tree.interface.items_tree if p.name == "Sample")
    mod[sock.identifier] = source


def hands(a, t, folder):
    (tag,) = t.props
    volume(a, t)
    ob = a.surfaces["Arm" + tag]
    with np.load(Path(folder) / (t.who + "-pads.npz")) as data:
        if signature(t) != str(data["signature"]):
            raise ValueError("Rebuild pressure for " + a.who)
        coords = data["coords"]
        offsets = np.zeros((t.F, len(coords), 3), "f")
        offsets[:, data["ids"]] = data["offsets"]
    obj = cache(t.who + " | pressure", offsets)
    put_coords(obj.data, coords)
    attach(ob, obj)
    a.pad_source = obj
    return obj


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("actors", nargs="*")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for n in args.actors or MOTIF:
        prepare(args.work, n, args.dest)
