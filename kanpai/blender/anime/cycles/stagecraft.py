"""Convert the full-body stage from the custom viewport renderer to Cycles."""

import bpy, numpy as np
from mathutils import Vector
from forms import colors, pigment, material
from anatomy import makeup
from style import complexion


def name(o):
    return o.name.split(".")[0]


def points(m):
    p = np.empty((len(m.vertices), 3), "f")
    m.vertices.foreach_get("co", p.ravel())
    return p


def assign(o, m):
    if o.material_slots:
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = m
    else:
        o.data.materials.append(m)


def makeup_lead(s):
    o = s.objects["New sculpt"]
    p = points(o.data)
    tags = np.empty_like(p)
    o.data.attributes["Groove"].data.foreach_get("vector", tags.ravel())
    rgb = makeup(p, tags)
    colors(o.data, rgb)
    m = o.active_material
    pigment(m)
    complexion(o, p)
    node = m.node_tree.nodes["Principled BSDF"]
    node.inputs["Subsurface Weight"].default_value = 0.08
    node.inputs["Subsurface Scale"].default_value = 0.003
    node.inputs["Roughness"].default_value = 0.47
    node.inputs["Specular IOR Level"].default_value = 0.24
    for o in s.objects:
        if name(o) == "Globe":
            o.active_material.node_tree.nodes["Principled BSDF"].inputs[
                "Specular IOR Level"
            ].default_value = 0.15


def wardrobe(s):
    cache = {}
    for o in list(s.objects):
        if o.type != "MESH" or o.hide_render:
            continue
        m = o.active_material
        if not m:
            continue
        tag = name(o)
        if tag == "Flash":
            o.hide_render = True
            continue
        if not m.name.startswith("0x"):
            continue
        base = np.array(m.diffuse_color[:3]) ** 1.24
        power = 0
        if tag in ("Festoon", "Window", "Bulb", "Lamp", "Glimmer", "Screen", "Snow"):
            power = {
                "Window": 3.4 if s.name != "19" else 1.65,
                "Bulb": 12,
                "Lamp": 9,
                "Glimmer": 1.7,
                "Festoon": 6,
                "Screen": 0.44,
                "Snow": 0.72,
            }[tag]
        if tag == "Oval" and o.parent and name(o.parent) == "Chochin":
            power = 3.6
        if tag == "Lager":
            power = 0.38
        if tag == "Foam":
            power = 0.11
        if tag == "River":
            base = np.array([0.011, 0.045, 0.121])
        if tag in ("Tailoring", "Trouser", "Wool", "Lapel", "Cashmere", "Silk"):
            base *= 0.84
        if tag == "Face":
            base *= np.array([0.87, 0.82, 0.82])
        if tag == "Coiffure":
            base *= 0.54
        key = (m.name, tag, power)
        if key not in cache:
            rough = (
                0.31
                if tag
                in (
                    "Lager",
                    "River",
                    "Stud",
                    "Lamp",
                    "Bottle",
                    "Glass foot",
                    "Handle",
                    "Rim",
                    "Iris",
                )
                else 0.55
            )
            mat = material(tag + " | " + m.name, base, rough)
            bs = mat.node_tree.nodes["Principled BSDF"]
            if tag in ("Wool", "Trouser", "Silk", "Cashmere", "Lapel", "Tailoring"):
                bs.inputs["Sheen Weight"].default_value = 0.14
            if tag == "Face" and "Vermilion" in o.data.attributes:
                tree = mat.node_tree
                a = tree.nodes.new("ShaderNodeAttribute")
                a.attribute_name = "Vermilion"
                mix = tree.nodes.new("ShaderNodeMixRGB")
                mix.inputs[1].default_value = (*base, 1)
                mix.inputs[2].default_value = (0.59, 0.115, 0.091, 1)
                tree.links.new(a.outputs["Fac"], mix.inputs[0])
                tree.links.new(mix.outputs[0], bs.inputs[0])
            if power:
                bs.inputs["Emission Color"].default_value = (*base, 1)
                bs.inputs["Emission Strength"].default_value = power
                mat.cycles.emission_sampling = "NONE"
            cache[key] = mat
        assign(o, cache[key])
    makeup_lead(s)


def lamps(s):
    def area(n, loc, at, tone, size, watts):
        light = bpy.data.lights.new(n, "AREA")
        light.shape = "DISK"
        light.size = size
        light.energy = watts
        light.color = tone
        o = bpy.data.objects.new(n, light)
        s.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return o

    s.world.use_nodes = True
    sky = s.world.node_tree.nodes["Background"]
    if s.name == "30b":
        sky.inputs[0].default_value = (0.036, 0.078, 0.205, 1)
        area("Moon", (-1, 3, 6), (0, 0, 1), (0.38, 0.62, 1), 5.8, 780)
        area("Water", (3, -3, 4), (0, 0, 1), (0.56, 0.67, 1), 4.5, 460)
        for x in [-7, -4, -1, 2, 5, 8]:
            area("Walk", (x, 1.37, 2.89), (x - 0.7, 0, 1.35), (1, 0.49, 0.18), 1.1, 73)
    elif s.name == "19":
        sky.inputs[0].default_value = (0.44, 0.52, 0.69, 1)
        area("Day", (-2, -2.7, 4), (0.9, -1, 1), (1, 0.83, 0.68), 3.5, 290)
        area("Soft", (3.5, 0.4, 4), (0.9, -1, 1), (0.75, 0.857, 1), 3, 490)
        area("Rim", (-2.6, 2, 3), (0, 0, 1), (0.7, 0.81, 1), 2, 175)
    else:
        sky.inputs[0].default_value = (0.17, 0.135, 0.196, 1)
        area("Window", (-2, -1.8, 3.2), (0, 0.4, 1.25), (1, 0.665, 0.424), 2.35, 230)
        area("Paper", (1.5, -1.5, 2), (0, 0.34, 1.35), (0.65, 0.77, 1.0), 1.95, 97)
        area("Gold", (0.72, 2.26, 2.4), (0, 0.46, 1.3), (1, 0.324, 0.11), 1.5, 255)
        area("Bar", (-2.1, 1.7, 2.92), (-1, 1, 1), (1, 0.43, 0.18), 1, 100)


def configure(s, width, samples):
    s.render.engine = "CYCLES"
    s.render.use_persistent_data = True
    s.render.resolution_percentage = 100
    s.render.resolution_x = width
    s.render.resolution_y = width * 9 // 16
    s.cycles.use_denoising = False
    s.cycles.max_bounces = 2
    s.cycles.diffuse_bounces = 1
    s.cycles.glossy_bounces = 1
    s.cycles.sample_clamp_indirect = 2
    s.cycles.sample_clamp_direct = 12
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = False
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = 0.24 if s.name == "30b" else -0.16
    for n in ["Detail", "Master"]:
        d = s.objects[n].data.dof
        d.use_dof = True
        d.focus_object = s.objects["Salaryman"]
        d.aperture_fstop = 2.6 if n == "Detail" else 4.6
        d.aperture_blades = 7
