"""Finish brow, complexion and lighting for the side-parted character. Run once on a fresh scene."""

import numpy as np
from forms import grain


def refine(sc):

    from costume import suit

    suit(sc)
    sc.objects["Breath"].delta_location.z = 44
    for suffix in ("", ".001"):
        eye = sc.objects["Globe" + suffix].active_material
        eye.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.135
    # Keep chin grain below the size of the cheek freckles.
    face = sc.objects["Face"]
    tree = face.active_material.node_tree
    masks = [n for n in tree.nodes if n.type == "TEX_VORONOI"]
    for m in masks:
        if m.inputs["Scale"].default_value > 100:
            m.inputs["Scale"].default_value = 173
        else:
            m.inputs["Scale"].default_value = 46
        ramp = m.outputs["Distance"].links[0].to_node.color_ramp
        ramp.elements[1].position *= 0.95
    skin = tree.nodes["Principled BSDF"]
    skin.inputs["Subsurface Weight"].default_value = 0.135
    grain(face.active_material, 142, 0.00022, 0.28)
    for suffix in ["", ".001"]:
        b = sc.objects["Eyebrow" + suffix].data
        pts = np.empty((len(b.points), 3), "f")
        b.attributes["position"].data.foreach_get("vector", pts.ravel())
        pts[:, 2] += 9 - abs(pts[:, 0]) * 0.135
        b.attributes["position"].data.foreach_set("vector", pts.ravel())
    sc.camera.data.lens = 59
    sc.camera.location.z -= 0.012
    sc.world.color = (0.079, 0.11, 0.176)
    sc.objects["Edge"].data.energy *= 0.26
    sc.objects["Key"].data.energy *= 0.82
    sc.objects["Sky"].data.energy *= 0.46
    sc.objects["Fill"].data.energy *= 0.78
    sc.view_settings.exposure = 0.16
