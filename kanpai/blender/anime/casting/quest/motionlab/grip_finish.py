"""Moving crests and the colour of the folds on the held hand only."""

import numpy as np

from grip_detail import detail
from handpose import sizes
from izakaya_finish import polish as base_polish, RELIEF
from izakaya_palm import read, weights
from joints import unit, smooth
from shapes import gauss

STRAIN = "Grip | normal displacement"


def expose_field(ob):
    """Store signed motion along the incoming skin normal on the final mesh."""
    tree = ob.modifiers[-1].node_group
    if tree.nodes.get(STRAIN):
        return
    move = next(
        n
        for n in tree.nodes
        if n.bl_idname == "GeometryNodeSetPosition" and n.inputs["Offset"].links
    )
    incoming = move.inputs["Geometry"].links[0].from_socket
    offset = move.inputs["Offset"].links[0].from_socket
    scalar = tree.nodes.new("ShaderNodeVectorMath")
    scalar.operation = "DOT_PRODUCT"
    scalar.location = (-320, -486)
    axis = tree.nodes.new("GeometryNodeInputNormal")
    axis.location = (-565, -566)
    store = tree.nodes.new("GeometryNodeStoreNamedAttribute")
    store.data_type = "FLOAT"
    store.domain = "POINT"
    store.name = STRAIN
    store.inputs["Name"].default_value = STRAIN
    store.location = (30, -120)
    move.location = (304, 220)
    link = tree.links.new
    link(offset, scalar.inputs[0])
    link(axis.outputs[0], scalar.inputs[1])
    link(incoming, store.inputs["Geometry"])
    link(scalar.outputs["Value"], store.inputs["Value"])
    link(store.outputs["Geometry"], move.inputs["Geometry"])


def polish(a):
    base_polish(a)
    t = a.take
    (tag,) = t.props
    ob = a.surfaces["Arm" + tag]
    expose_field(ob)
    mesh = ob.data
    xyz = read(mesh)
    normal = read(mesh, "normal")
    scale = sizes(t.who)
    w, end = weights(ob, mesh)
    # Two short, arched folds around each PIP instead of a ring all the
    # way around the finger. Taper toward the side web and before the nail.
    band = np.zeros(len(xyz))
    bed = band.copy()
    for j in range(2, 6):
        joint = t.rest[f"Finger.{j}.2" + tag]
        ray = unit(joint[1] - joint[0])
        u = (xyz - joint[0]) * 1000 / scale
        d = u @ ray
        side = 1 if tag == ".L" else -1
        back = normal[:, 0] * side
        guide = d + 0.023 * u[:, 1] ** 2
        track = w[:, j] * (1 - end) * smooth((back + 0.21) / 0.98)
        band += track * (gauss(guide - 2, 2.25) + 0.65 * gauss(guide + 4.6, 2.63))
        bed += track * gauss(guide, 10.2)
    vals = np.empty(len(xyz), "f")
    attr = mesh.attributes[RELIEF].data
    attr.foreach_get("value", vals)
    attr.foreach_set("value", np.asarray(vals + 0.19 * bed - 0.62 * band, "f"))
    rgba = np.empty((len(xyz), 4), "f")
    colour = mesh.color_attributes["Pigment"].data
    colour.foreach_get("color", rgba.ravel())
    rgba[:, :3] *= 1.0 - band[:, None] * [0.105, 0.175, 0.17] - bed[:, None] * [0.018, 0.052, 0.044]
    colour.foreach_set("color", rgba.ravel())
    mesh.update()
    tree = a.skin.node_tree
    colour = tree.nodes["Principled BSDF"].inputs["Base Color"]
    source = colour.links[0].from_socket
    value = tree.nodes.new("ShaderNodeAttribute")
    value.attribute_name = STRAIN
    value.location = (-1150, 450)
    # Gentle blanching of compressed skin, a little warmth at the sides.
    # At zero deformation the original skin is unchanged on the rest of
    # the cast, including faces sharing this material.
    for k, sign, tint in (
        (0, -712.0, (1.105, 1.117, 1.09, 1.0)),
        (1, 630.0, (1.012, 0.921, 0.895, 1.0)),
    ):
        factor = tree.nodes.new("ShaderNodeMath")
        factor.operation = "MULTIPLY"
        factor.use_clamp = True
        factor.inputs[1].default_value = sign
        factor.location = (-865, 600 - 205 * k)
        mix = tree.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.location = (-610 + k * 211, 401)
        mix.inputs[2].default_value = tint
        tree.links.new(value.outputs["Fac"], factor.inputs[0])
        tree.links.new(factor.outputs[0], mix.inputs[0])
        tree.links.new(source, mix.inputs[1])
        source = mix.outputs[0]
    tree.links.new(source, colour)
    detail(a, value.outputs["Fac"])
