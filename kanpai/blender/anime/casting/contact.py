"""Surface contact after the garment solver, before subdivision and thickness.
Nearest triangle point and interpolated normal refer to the *deformed* skin.
All terms are in metres. Contact is one-sided in a finite band.
"""

import bpy


def contact_group():
    name = "Clearance | surface"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    t = bpy.data.node_groups.new(name, "GeometryNodeTree")
    for pin, kind, direction in [
        ("Geometry", "Geometry", "INPUT"),
        ("Collider", "Object", "INPUT"),
        ("Gap", "Float", "INPUT"),
        ("Band", "Float", "INPUT"),
        ("Geometry", "Geometry", "OUTPUT"),
    ]:
        t.interface.new_socket(name=pin, in_out=direction, socket_type="NodeSocket" + kind)
    link = t.links.new

    def node(kind, x, y):
        u = t.nodes.new(kind)
        u.location = x, y
        return u

    def connect(value, to):
        if isinstance(value, (float, int)):
            to.default_value = value
        else:
            link(value, to)

    def scalar(op, x, y, a, b):
        n = node("ShaderNodeMath", x, y)
        n.operation = op
        connect(a, n.inputs[0])
        connect(b, n.inputs[1])
        return n.outputs[0]

    def vector(op, x, y, a, b):
        n = node("ShaderNodeVectorMath", x, y)
        n.operation = op
        connect(a, n.inputs[0])
        connect(b, n.inputs[3 if op == "SCALE" else 1])
        return n.outputs[int(op == "DOT_PRODUCT")]

    inp = node("NodeGroupInput", -1680, 761)
    obj = node("GeometryNodeObjectInfo", -1420, 410)
    obj.transform_space = "ORIGINAL"
    link(inp.outputs["Collider"], obj.inputs["Object"])
    geo = obj.outputs["Geometry"]
    normal = node("GeometryNodeInputNormal", -1312, 28)
    at = node("GeometryNodeInputPosition", -1312, 644)
    prox = node("GeometryNodeProximity", -1052, 577)
    proj = node("GeometryNodeSampleNearestSurface", -1052, 239)
    proj.data_type = "FLOAT_VECTOR"
    link(geo, prox.inputs["Geometry"])
    link(geo, proj.inputs["Mesh"])
    link(normal.outputs[0], proj.inputs["Value"])
    delta = vector("SUBTRACT", -822, 574, at.outputs[0], prox.outputs["Position"])
    dot = vector("DOT_PRODUCT", -591, 514, delta, proj.outputs["Value"])
    deficit = scalar("SUBTRACT", -386, 609, inp.outputs["Gap"], dot)
    ip = scalar("MAXIMUM", -161, 558, deficit, 0)
    # Outside the search band the sign is unreliable, e.g. near an
    # intentionally open boundary well inside a sleeve.
    edge = scalar("SUBTRACT", -604, 234, inp.outputs["Band"], prox.outputs["Distance"])
    fade = scalar("MULTIPLY", -358, 236, edge, 117.0)
    fade.node.use_clamp = True
    dist = scalar("MULTIPLY", 65, 502, ip, fade)
    force = vector("SCALE", 283, 334, proj.outputs["Value"], dist)
    move = node("GeometryNodeSetPosition", 516, 643)
    link(inp.outputs[0], move.inputs["Geometry"])
    link(force, move.inputs["Offset"])
    out = node("NodeGroupOutput", 736, 640)
    link(move.outputs[0], out.inputs[0])
    return t


def clear_surface(ob, collider, gap=0.007, band=0.046):
    mod = ob.modifiers.new("Contact | " + collider.name, "NODES")
    t = mod.node_group = contact_group()
    pins = {"Collider": collider, "Gap": gap, "Band": band}
    for k in t.interface.items_tree:
        if k.name in pins:
            mod[k.identifier] = pins[k.name]
    place = next(
        (i for i, x in enumerate(ob.modifiers) if x.type in ("SUBSURF", "SOLIDIFY")),
        len(ob.modifiers) - 1,
    )
    ob.modifiers.move(len(ob.modifiers) - 1, place)


def secondary(a, ob, inside, name):
    if name.startswith(("Lantern", "Bunched sleeve", "Set sleeve", "Indigo sleeve")):
        collider = a.surfaces.get("Arm" + name[-2:])
        if not collider:
            return
        gap = 0.008 if a.male else 0.0064
        clear_surface(ob, collider, gap, 0.043 if a.male else 0.032)
        clear_surface(inside, collider, 0.0031, 0.043 if a.male else 0.032)
