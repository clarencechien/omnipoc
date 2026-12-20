"""Colourways and layered facings tailored on the animated torso."""

import numpy as np
from forms import material
from stagecraft import name
from frame import skin_matrices, weave
import limbs, torso, facings3d


def dress(s, r, p, stats):
    who = r.name[4:]
    root = s.objects[who + ".Spine"]
    shirt = next(o for o in root.children if name(o) == "Tailoring")
    cloth = weave("Woven " + who, facings3d.DYES[who], 0.13)
    dye = facings3d.DYES[who]
    if s.get("human_capture"):
        import wardrobe

        if s.get("sewn"):
            wardrobe.DYES.update(Bob=(0.66, 0.218, 0.146), Pony=(0.718, 0.312, 0.022))
        cloth = wardrobe.cloth(who)
        dye = wardrobe.DYES[who]
    white = weave("Ivory", (0.89, 0.794, 0.69))
    skin = material(
        "Armature skin",
        np.array([0.822, 0.423, 0.249]) * {"Senior": 0.87, "Host": 0.88}.get(who, 1),
        0.57,
        0.08,
    )
    if s.get("silhouette_fit"):
        r["silhouette_fit"] = True
    q = torso.block(s, r, p, shirt, skin, stats)
    limbs.fit(s, r, p, stats, q, skin, cloth, white, skin_matrices(r, p))
    if s.get("sewn"):
        import beauty

        beauty.waist(s, r, p, stats, q)
    jacket = s.objects["Suit " + who]
    jacket.modifiers["Press"].render_levels = 2
    edge = jacket.modifiers.new("Faced edge", "SOLIDIFY")
    edge.thickness = 0.0035
    edge.offset = -0.7
    shirt.data.materials[0] = cloth
    for face in shirt.data.polygons:
        face.material_index = 0
    if s.get("silhouette_fit"):
        import proportions

        proportions.collar(who, root, q, white, cloth)
        proportions.shoes(s, who)
    facings3d.surface_details(s, who, root, q, cloth, white, dye)
