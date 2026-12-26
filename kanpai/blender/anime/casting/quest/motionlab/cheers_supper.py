"""The long table, same sharing menu and china as the earlier party scene."""

import numpy as np

# The earlier candle blow-out precedes 28d. Keep the house menu on the
# table after the dessert stand has been taken away. Z is the real top.
# The free fingertips sweep down to the rear edge on the last beats.
# Hold the table forward through the whole shot so the wrist can relax.
TABLE = (0.042, -0.364, 0.72525)
SIZE = (2.486, 1.105)


def service(company):
    from scenery import Parts, material, wood
    from shapes import blank, setv
    from snacks import service as dinner
    from studio import lamp

    s = company.s
    previous = set(s.objects)
    root = blank("Evening | return to the long table", loc=(*TABLE[:2], 0.0))
    p = Parts()
    w, d = SIZE
    h = TABLE[2]
    rail = wood("Long table | mortises", "4a1e17", "963e23", (1.37, 46.1, 19.0), 0.402)
    leg = wood("Long table | cherry", "582015", "b85a2d", (53.0, 33.4, 2.12), 0.361)
    trim = material("Long table | copper", "b16d3d", 0.364, 0.322, metal=0.518)
    groove = material("Long table | join", "3f1714", 0.542, 0.118)
    p.box(groove, (0, 0, h - 0.041), (w - 0.011, d - 0.008, 0.039))
    for side in (-1, 1):
        p.box(rail, (0, side * (d / 2 - 0.088), h - 0.11), (w - 0.153, 0.047, 0.105))
        p.box(rail, (side * (w / 2 - 0.095), 0, h - 0.11), (0.052, d - 0.197, 0.104))
        for front in (-1, 1):
            x, y = side * (w / 2 - 0.132), front * (d / 2 - 0.126)
            p.box(leg, (x, y, (h - 0.06) / 2), (0.104, 0.104, h - 0.06))
            p.box(trim, (x, y, 0.048), (0.106, 0.106, 0.018))
    p.bake("Evening | table rails", parent=root, edge=0.0023)
    for i, (tone, color) in enumerate(
        (
            ("5c231c", "b76632"),
            ("672e1d", "c46d34"),
            ("5d261b", "bf5b31"),
            ("632d1d", "c97032"),
            ("5e2617", "ba5d31"),
            ("54201c", "b56130"),
        )
    ):
        board = wood(
            f"Long table | edge grain {i}", tone, color, (1.587, 79.5 + i * 2, 25.0), 0.312
        )
        surface = board.node_tree.nodes.get("Principled BSDF")
        setv(surface, Specular_IOR_Level=0.335, Coat_Weight=0.34, Coat_Roughness=0.218)
        p.box(board, (0, (i - 2.5) * d / 6, h - 0.025), (w, d / 6 - 0.00061, 0.05))
    p.bake("Evening | serving boards", parent=root, edge=0.00125)
    old = set(s.objects)
    dinner(s, company)
    china = [ob for ob in s.objects if ob not in old]
    for ob in china:
        if ob.parent is None:
            ob.parent = root

    # A warm overhead pool just on the shared dishes. Light linking keeps
    # the food legible without lifting every throat and hand from below.
    import bpy

    set_pieces = [o for o in s.objects if o not in previous and o.type == "MESH"]
    collection = bpy.data.collections.new("Evening | supper light")
    for ob in set_pieces:
        collection.objects.link(ob)
    pool = lamp(
        s,
        "Evening | kitchen spill",
        (-0.274, -0.014, 2.584),
        TABLE,
        90.0,
        (1.16, 0.56),
        (1.0, 0.754, 0.49),
    )
    pool.light_linking.receiver_collection = collection
    return set_pieces
