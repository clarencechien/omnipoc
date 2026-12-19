"""Path-traced stills using the same deformed lead, isolated in a portrait studio."""

from pathlib import Path
import argparse
import math
import sys

import bpy
import numpy as np
from mathutils import Vector, Euler

ROOT = Path(__file__).resolve().parent


def role(o):
    while o and o.type != "ARMATURE":
        o = o.parent
    return o.name if o else ""


def iris(ob, bsdf, tree):
    # The UV is attached to the actual cornea. Project iris coordinates for
    # this exposure, independently of eyelid compression.
    x0, w, h, _ = ob["optics"]
    eye = ob.parent
    detail = eye.delta_scale.z > 1.1
    look = next(o for o in eye.children if o.name.startswith("Gaze"))
    image = bpy.data.images.new("Corneal pigment", 512, 512, alpha=True, float_buffer=True)
    Y, X = np.mgrid[-1:1:512j, -1:1:512j] * 3.0
    r = np.hypot(X, Y)
    angle = np.arctan2(Y, X)
    pattern = np.sin(angle * 49 + 4 * r + np.sin(17 * angle)) + np.cos(123 * angle + 9 * r)
    shade = np.clip((1 - r) * 6, 0, 1) * np.clip((r - 0.48) * 7, 0, 1)
    tint = (0.69 - 0.35 * Y + 0.09 * pattern + 0.26 * np.exp(-(((r - 0.68) / 0.12) ** 2))) * shade
    cols = np.array([0.014, 0.005, 0.003]) + tint[..., None] * np.array([0.168, 0.061, 0.017])
    cols = np.where((r < 1)[..., None], cols, [0.82, 0.71, 0.608])
    cols += np.exp(-(((X + 0.33) ** 2 + (Y - 0.35) ** 2) / 0.01))[..., None] * 0.98
    if detail:
        cols += np.exp(-(((X + 0.32) ** 2 + (Y - 0.32) ** 2) / 0.015))[..., None] * 1.4
        cols += np.exp(-(((X - 0.41) ** 2 + (Y + 0.34) ** 2) / 0.004))[..., None] * 0.68
        cols *= 1 - 0.4 * np.maximum(Y[..., None] - 0.2, 0).clip(0, 1)
    image.pixels.foreach_set(np.dstack((cols, np.ones_like(r))).astype("f").ravel())
    image.update()
    uv = ob.data.uv_layers.new(name="Eye")
    for i, loop in enumerate(ob.data.loops):
        pos = ob.data.vertices[loop.vertex_index].co
        u = pos.x - x0 - look.location.x - look.delta_location.x + 0.003 * math.copysign(1, x0)
        v = (
            pos.z * eye.scale.z * eye.delta_scale.z
            - look.location.z
            - look.delta_location.z
            - 0.001
        )
        uv.data[i].uv = (
            0.5 + u / (0.110 if detail else 0.095),
            0.5 + v / (0.111 if detail else 0.096),
        )
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.extension = "EXTEND"
    tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.145


def skin(o, bsdf, tree, rgb):
    m = o.data
    pts = np.array([v.co[:] for v in m.vertices])
    x, y, z = pts.T

    def spot(cx, cz, rx, rz):
        return np.exp(-(((abs(x) - cx) / rx) ** 2 + ((z - cz) / rz) ** 2)) * np.clip(-y * 12, 0, 1)

    lip = np.zeros(len(m.vertices), "f")
    m.attributes["Vermilion"].data.foreach_get("value", lip)
    rouge = 0.68 * spot(0.094, -0.068, 0.05, 0.044) + 0.76 * spot(0, -0.072, 0.038, 0.028)
    shadow = 0.35 * spot(0.064, -0.005, 0.059, 0.038)
    pigment = rgb * (1 - rouge[:, None] * np.array([0, 0.56, 0.38])) * (1 - shadow[:, None])
    pigment *= 1 - 0.43 * spot(0, -0.197, 0.143, 0.048)[:, None]
    pigment *= 1 - 0.18 * spot(0, -0.11, 0.063, 0.012)[:, None]
    pigment *= 1 - 0.29 * spot(0.065, -0.124, 0.011, 0.019)[:, None]
    pigment *= 1 - 0.22 * spot(0.084, -0.045, 0.055, 0.012)[:, None]
    pigment *= 1 - 0.19 * spot(0.068, 0.02, 0.064, 0.019)[:, None]
    pigment *= np.array([0.92, 0.765, 0.63])
    pigment = pigment * (1 - lip[:, None] * 0.68) + lip[:, None] * [0.23, 0.046, 0.04]
    attr = m.color_attributes.new(name="Complexion", type="FLOAT_COLOR", domain="POINT")
    attr.data.foreach_set("color", np.column_stack((pigment, np.ones(len(x)))).astype("f").ravel())
    vc = tree.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Complexion"
    # The melanin variation is locked to the surface, not the camera.
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 82.0
    noise.inputs["Detail"].default_value = 1.5
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.56
    ramp.color_ramp.elements[1].position = 0.77
    ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[1].color = (0.45, 0.23, 0.18, 1)
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.66
    tree.links.new(noise.outputs["Fac"], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], mix.inputs[2])
    tree.links.new(vc.outputs[0], mix.inputs[1])
    tree.links.new(mix.outputs[0], bsdf.inputs["Base Color"])
    texture = tree.nodes.new("ShaderNodeTexNoise")
    texture.inputs["Scale"].default_value = 204.0
    texture.inputs["Detail"].default_value = 2.0
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.00065
    tree.links.new(texture.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def materials(s):
    cache = {}
    for ob in s.objects:
        if ob.type != "MESH":
            continue
        if role(ob) != "Rig.Lead" or ob.hide_render or ob.get("preview_only"):
            ob.hide_render = True
            continue
        kind = ob.name.split(".")[0]
        original = ob.active_material
        if original is None:
            continue
        key = kind, original.name, ob.name if kind == "Sclera" else ""
        if key in cache:
            ob.material_slots[0].link = "OBJECT"
            ob.material_slots[0].material = cache[key]
            continue
        mat = bpy.data.materials.new(kind + " • portrait")
        cache[key] = mat
        mat.use_nodes = True
        tree = mat.node_tree
        bsdf = tree.nodes.get("Principled BSDF")
        ob.material_slots[0].link = "OBJECT"
        ob.material_slots[0].material = mat
        rgb = np.array(original.diffuse_color[:3])
        bsdf.inputs["Base Color"].default_value = (*rgb, 1)
        bsdf.inputs["Roughness"].default_value = 0.57
        if kind == "Sclera":
            iris(ob, bsdf, tree)
        elif kind in ("Face", "Eyelid", "Ear", "Neck", "Helix"):
            bsdf.inputs["Base Color"].default_value = (*(rgb * np.array([0.92, 0.765, 0.63])), 1)
            bsdf.inputs["Subsurface Weight"].default_value = 0.26
            bsdf.inputs["Subsurface Scale"].default_value = 0.0038
            bsdf.inputs["Roughness"].default_value = 0.48
            if kind == "Face":
                skin(ob, bsdf, tree, rgb)
        elif kind in ("Coiffure", "Hair fibres", "Rim", "Brow hair"):
            bsdf.inputs["Roughness"].default_value = 0.22 if kind == "Rim" else 0.49
            bsdf.inputs["Anisotropic"].default_value = 0.52
            if kind == "Hair fibres":
                bsdf.inputs["Base Color"].default_value = (0.108, 0.044, 0.016, 1)
        elif kind in ("Wool", "Tailoring", "Lapel", "Cashmere", "Shirt collar"):
            bsdf.inputs["Sheen Weight"].default_value = 0.29
            bsdf.inputs["Roughness"].default_value = 0.72


def wisps(scene, head):
    """Subdivide guide ribbons into tapered, scattered child hairs for Cycles."""
    obj = next(q for q in head.children_recursive if q.name.startswith("Hair fibres"))
    src = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    xyz = np.empty((len(src.vertices), 3), "f")
    src.vertices.foreach_get("co", xyz.ravel())
    xyz = xyz.reshape(-1, 2, 3)
    mid = xyz.mean(axis=1)
    cross = xyz[:, 1] - xyz[:, 0]
    length = np.linalg.norm(cross, axis=1)
    good = length > 1e-7
    along = np.gradient(mid, axis=0)
    normal = np.cross(cross, along)
    normal /= np.maximum(1.0e-8, np.linalg.norm(normal, axis=1, keepdims=True))
    normal *= np.sign((normal * (mid - [0, 0.01, 0.03])).sum(axis=1, keepdims=True))
    # At a root the strip has zero width. Carry the neighbouring tangent
    # across that endpoint so the generated hair emerges from the base.
    roots = np.where(~good & np.roll(good, -1))[0]
    index = np.maximum(np.searchsorted(roots, np.arange(len(mid)), side="right") - 1, 0)
    rng = np.random.default_rng(197)
    verts = []
    polys = []
    ids = np.where(good[1:] | good[:-1])[0] * 2
    for j in range(9):
        jitter = rng.normal(0.0, 1.0, (len(roots), 3))[index]
        loft = np.abs(jitter[:, 0]) * 0.0055 + 0.002
        phase = jitter[:, 1]
        width = 0.00021 + 0.00011 * jitter[:, 2].clip(-1, 1)
        centre = mid + normal * loft[:, None] + cross * (phase * 2.9)[:, None]
        side = cross * (width / np.maximum(0.0006, length))[:, None]
        verts.append(np.stack([centre - side, centre + side], axis=1).reshape(-1, 3))
        polys.append(np.stack((ids, ids + 1, ids + 3, ids + 2), axis=1) + j * len(mid) * 2)
    data = bpy.data.meshes.new("Fine strands")
    data.from_pydata(np.vstack(verts).tolist(), [], np.vstack(polys).tolist())
    data.update()
    fibers = bpy.data.objects.new("Fine strands", data)
    scene.collection.objects.link(fibers)
    fibers.matrix_world = obj.matrix_world
    for color in [
        (0.034, 0.010, 0.005),
        (0.071, 0.027, 0.013),
        (0.125, 0.052, 0.019),
        (0.035, 0.015, 0.006),
    ]:
        mat = bpy.data.materials.new("Sable")
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*color, 1)
        shader.inputs["Roughness"].default_value = 0.39
        data.materials.append(mat)
    pigments = rng.integers(0, 4, (len(verts), len(roots)), dtype="i")
    data.polygons.foreach_set("material_index", pigments[:, index[ids // 2]].ravel())


def studio(args):
    bpy.ops.wm.open_mainfile(
        filepath=str((args.shots / f"{args.cut}.blend").resolve()), load_ui=False
    )
    s = bpy.context.scene
    s.frame_set(args.frame)
    materials(s)
    focus = s.objects["Lead.Head"]
    head = next(q for q in focus.children if q.name.startswith("Portrait"))
    if head.get("refined"):
        wisps(s, head)
    centre = focus.matrix_world @ Vector((0, -0.04, -0.04))
    orientation = focus.matrix_world.to_quaternion()
    view = (
        orientation
        @ Euler((math.radians(args.elevation), 0, math.radians(args.angle))).to_quaternion()
    )
    centre += view @ Vector((-0.047 * math.sin(math.radians(args.angle)), 0.0, 0.0))

    def place(label, data, offset):
        ob = bpy.data.objects.new(label, data)
        s.collection.objects.link(ob)
        ob.location = centre + view @ Vector(offset)
        ob.rotation_euler = (centre - ob.location).to_track_quat("-Z", "Y").to_euler()
        return ob

    camera = bpy.data.cameras.new("Portrait")
    camera.lens = 85
    s.camera = place("Portrait camera", camera, (0, -1.37, 0))
    for name, pos, size, power, color in [
        ("Softbox", (-0.72, -0.83, 0.87), 0.61, 30, (1, 0.783, 0.603)),
        ("Sky", (0.87, -0.53, 0.43), 1.21, 8, (0.56, 0.76, 1.0)),
        ("Warm rim", (-0.58, 0.46, 0.61), 0.4, 62, (1, 0.51, 0.205)),
        ("Kicker", (0.5, 0.53, 0.43), 0.61, 26, (0.51, 0.68, 1.0)),
        ("Eye light", (-0.03, -1.18, 0.09), 0.17, 2, (1, 0.97, 0.87)),
    ]:
        light = bpy.data.lights.new(name, "AREA")
        light.energy = power
        light.shape = "DISK"
        light.size = size
        light.color = color
        place(name, light, pos)
    s.world.color = (0.052, 0.071, 0.101)
    s.render.engine = "CYCLES"
    s.cycles.samples = args.samples
    s.cycles.use_denoising = False
    s.cycles.max_bounces = 5
    s.cycles.sample_clamp_indirect = 2.5
    s.render.resolution_x = args.width
    s.render.resolution_y = round(args.width * 1.22)
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    if args.oidn:
        # Distribution builds may omit Cycles' optional denoiser. Filter
        # scene-linear RGB before the AgX display transform in that case.
        import tempfile
        import subprocess

        with tempfile.TemporaryDirectory() as tmp:
            s.render.filepath = str(Path(tmp) / "raw.exr")
            s.render.image_settings.file_format = "OPEN_EXR"
            bpy.ops.render.render(write_still=True)
            image = bpy.data.images.load(s.render.filepath)
            w, h = image.size
            rgba = np.empty((h, w, 4), "f")
            image.pixels.foreach_get(rgba.ravel())
            rgb = np.ascontiguousarray(rgba[:, :, :3])
            raw, clean = Path(tmp) / "input.npy", Path(tmp) / "clean.npy"
            np.save(raw, rgb)
            subprocess.run(["python3", str(ROOT / "denoise.py"), str(raw), str(clean)], check=True)
            filtered = np.load(clean)
            rgba[:, :, :3] = filtered
            image.pixels.foreach_set(rgba.ravel())
            s.render.image_settings.file_format = "PNG"
            image.save_render(str(args.output.resolve()), scene=s)
    else:
        s.render.filepath = str(args.output.resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    sys.path[:0] = [str(ROOT), str(ROOT.parent / "cast"), str(ROOT.parent / "full")]
    p = argparse.ArgumentParser()
    p.add_argument("--shots", type=Path, default=ROOT / "shots")
    p.add_argument("--cut", choices=["11", "19", "28d", "30b"], required=True)
    p.add_argument("--frame", type=int, required=True)
    p.add_argument("--angle", type=float, default=0)
    p.add_argument("--elevation", type=float, default=0)
    p.add_argument("--oidn", action="store_true")
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--width", type=int, default=704)
    p.add_argument("--output", type=Path, required=True)
    studio(p.parse_args(sys.argv[sys.argv.index("--") + 1 :]))
