"""Local hand colour and relief, sampled before deformation.

Millimetres in the bind frame. Nothing here moves a vertex. The gripped
surface, including its change in shape with load, lives in izakaya_palm.
"""

import numpy as np

from izakaya_palm import read, weights
from handpose import sizes
from joints import smooth, unit
from shapes import col, gauss, mix, setv

RELIEF = "Hand | relief in mm"


def model(a, t, side):
    ob = a.surfaces["Arm" + side]
    m = ob.data
    p = read(m)
    normal = read(m, "normal")
    w, tip = weights(ob, m)
    scale = sizes(a.who)
    wrist = t.rest["Wrist" + side][0]
    sign = 1 if side == ".L" else -1
    knuckles = np.stack([t.rest[f"Finger.{j}.1" + side][0] for j in range(2, 6)])
    along = unit(knuckles.mean(0) - wrist)
    width = unit(knuckles[0] - knuckles[3])
    back = unit(np.cross(along, width))
    back *= sign * np.sign(back[0])
    radial = unit(width - np.dot(width, along) * along)

    def local(p):
        return ((p - wrist) * 1000 / scale) @ np.stack((along, radial, back), axis=1)

    u, v, z = local(p).T
    x, y, _ = local(knuckles).T
    palm = w[:, 0]
    dorsal = smooth((normal @ back + 0.22) / 0.89)
    front = smooth((0.24 - normal @ back) / 0.99)
    # The ulnar styloid sits behind the fold. The radius is further
    # forward and wider. Keep the underside soft on either side of it.
    styloid = gauss(u + 6.6, 10.8) * gauss(v + 20, 12.7)
    radius = gauss(u - 4.7, 13.5) * gauss(v - 22, 16)
    bulge = palm * (0.83 * styloid + 0.42 * radius) * smooth((z + 8) / 14)
    # Two shallow arcs under the wrist, tapering before either edge.
    f = u - 8.0 + 0.0091 * v * v + 0.097 * v
    creases = (
        (gauss(f, 4.1) + 0.39 * gauss(f + 9.0, 3.9))
        * gauss(v - 3, 26)
        * palm
        * (0.127 + 0.873 * front)
    )
    valley = gauss(f + 7.5, 9.0) * gauss(v, 27.8) * dorsal * palm
    # The four rays diverge at the metacarpals. One small highlight at
    # each joint and a shallow depression between knuckles, fading back
    # towards the extensor retinaculum.
    fraction = smooth((u - 2) / x.mean())
    spread = 0.36 + 0.64 * fraction
    lanes = v[:, None] - spread[:, None] * y
    ray = np.max(gauss(lanes, 5.25), axis=1)
    plane = gauss(u - x.mean() * 0.63, x.mean() * 0.44) * dorsal * palm
    rise = np.max(gauss(u[:, None] - x, 11.75) * gauss(lanes, 9.45), axis=1) * dorsal
    # Joint folds are projected in their own bind frame. Weighting by
    # digit prevents a crease from painting the neighbouring finger.
    pink = np.zeros(len(p))
    digit = np.zeros_like(pink)
    for j in range(1, 6):
        for k in (2, 3):
            joint = t.rest[f"Finger.{j}.{k}" + side]
            axis = unit(joint[1] - joint[0])
            r = (p - joint[0]) * 1000 / scale
            s = r @ axis
            fade = w[:, j] * (1.0 - 0.56 * tip)
            pink += fade * gauss(s, 8.8)
            digit += fade * (gauss(s + 0.5, 2.24) + 0.61 * gauss(s - 3.7, 1.85))
    relief = 1.0 if a.senior else 0.84 if a.male else 0.61
    lift = (
        bulge
        - 0.32 * creases
        - 0.25 * valley
        + 0.52 * rise
        + relief * (0.64 * ray - 0.17) * plane
        + 0.25 * pink
        - 0.39 * digit * (0.48 + 0.52 * front)
    )
    data = m.attributes.new(RELIEF, "FLOAT", "POINT")
    data.data.foreach_set("value", np.asarray(lift * scale, "f"))
    colour = m.color_attributes["Pigment"].data
    rgba = np.empty((len(p), 4), "f")
    colour.foreach_get("color", rgba.ravel())
    # Warm the pads and flexure creases. Leave space under the key light
    # for a highlight on top of each knuckle.
    pink = np.minimum(0.39, 0.29 * pink + 0.16 * rise + 0.14 * bulge + 0.12 * creases)
    rgba[:, :3] = mix(rgba[:, :3], col("c65c46"), pink)
    shadow = 0.107 * valley + 0.125 * creases + 0.16 * relief * plane * (1 - ray) + 0.067 * digit
    rgba[:, :3] *= (1.0 - shadow[:, None]) * np.array([0.982, 0.957, 0.945])
    colour.foreach_set("color", rgba.ravel())
    m.update()


def polish(a):
    for side in (".R", ".L"):
        model(a, a.take, side)
    # Layer over the fine skin grain already present on the shader.
    # The leg material is shared and has no relief attribute.
    tree = a.skin.node_tree
    shader = tree.nodes["Principled BSDF"]
    attr = tree.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = RELIEF
    attr.location = (-740, -426)
    bump = tree.nodes.new("ShaderNodeBump")
    bump.location = (-183, -360)
    setv(bump, Strength=0.86, Distance=0.001)
    n = shader.inputs["Normal"]
    if n.links:
        tree.links.new(n.links[0].from_socket, bump.inputs["Normal"])
    tree.links.new(attr.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs[0], n)
