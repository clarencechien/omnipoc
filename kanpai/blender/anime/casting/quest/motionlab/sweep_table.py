"""World-space garment stops for the pub. Values in metres.

The seated layer order is shirt, coat, tabletop. Fabric above the table
can slide on it, trousers turn underneath, the waist stays on the chair
side. A single nearest-face projection would choose the wrong side.
"""

import numpy as np
from typing import NamedTuple

PUB = frozenset("03 09 10 11 12 13 21 26 27 28a 28b 28c".split())
SIDES = {"Bob": -1, "Pony": -1, "Junior": 1, "Senior": 1, "Lead": 1, "Host": -1}


def outside_planes(points, lower, upper):
    """One bit per separating plane, allowing for the final single-precision BVH."""
    radius = 2.0e-6
    code = np.zeros(len(points), dtype=np.uint8)
    for axis in range(3):
        code |= (points[:, axis] < lower[axis] - radius).astype(np.uint8) << (2 * axis)
        code |= (points[:, axis] > upper[axis] + radius).astype(np.uint8) << (2 * axis + 1)
    return code


def may_cross(points, lower, upper, corners, starts):
    """Reject only if each polygon is wholly beyond one of the six planes.

    A quad need not be planar. Blender can change its diagonal as it bends.
    Test all corners of each polygon and never reuse an earlier triangulation.
    """
    code = outside_planes(points, lower, upper)
    return bool(np.any(np.bitwise_and.reduceat(code[corners], starts) == 0))


def crossing_mesh(points, triangles, lower, upper):
    """Trim only triangles entirely outside a single face of the table.

    Vertices can all miss the box while an edge or the interior crosses it.
    The final BVH uses single precision, so keep candidates close to a plane.
    """
    code = outside_planes(points, lower, upper)
    a, b, c = triangles.T
    keep = (code[a] & code[b] & code[c]) == 0
    chosen = triangles[keep]
    if not len(chosen):
        return points[:0], chosen
    used, indices = np.unique(chosen.ravel(), return_inverse=True)
    return points[used], indices.reshape(-1, 3).astype(np.int32)


class Bench(NamedTuple):
    axis: int  # Normal at the seat side. 0 for X, 1 for Y.
    low: float
    high: float
    left: float
    right: float
    base: float
    top: float


PUB_TABLE = Bench(1, -0.55, 0.55, -1.23, 1.23, 0.660, 0.720)
PUB_BAR = Bench(1, 1.115, 1.805, -4.07, -1.33, 0.920, 1.0)
BARS = {
    "04": Bench(1, -1.1035, -0.2985, -1.25, 1.25, 0.682, 0.738),
    "05": Bench(1, -0.46, 0.147, -2.38, 2.38, -0.092, 0.0),
    "07": Bench(1, -0.9215, -0.2045, -1.345, 1.345, 0.682, 0.738),
    "08": Bench(1, -0.46, 0.498, -2.38, 2.38, -0.092, 0.0),
    "18": Bench(1, 0.1825, 0.6335, -0.8095, 1.7615, 0.8635, 0.9225),
    "19": Bench(0, -0.58, 0.58, -2.175, 1.475, 0.660, 0.720),
    "25": Bench(1, -0.46, 0.147, -2.38, 2.38, -0.092, 0.0),
}


def surface(t):
    if t.shot in PUB:
        if t.who == "Host" and t.shot != "10":
            # He stands behind the bar, except when delivering the cake.
            return PUB_BAR, 1
        return PUB_TABLE, SIDES[t.who]
    if t.shot not in BARS:
        return None
    table = BARS[t.shot]
    pos = np.median(t.world[:, table.axis, 3])
    return table, (1 if pos > (table.low + table.high) * 0.5 else -1)


def toast(t):
    """Seat the hips farther back and hinge into the clink from the waist.

    Rotate around the loaded shoulder, keeping its world position fixed.
    Both hands remain at their table marks. The pelvis may lift off the
    stool but the feet do not get lifted with it.
    """
    from joints import T, mul, point, length, xr, aim, vec
    from sweep_motion import hinge
    from sweep_gait import landing, shoe

    if t.who in ("Host", "Lead"):
        return
    direction = SIDES[t.who]
    (tag,) = t.props
    other = ".L" if tag == ".R" else ".R"
    offset = {"Senior": 0.105, "Junior": 0.073, "Bob": 0.074, "Pony": 0.079}[t.who]
    target = point(t.world, t.at("Wrist" + tag))
    old_handle = t.world @ t.props[tag]
    # The real drink handles move in the guest's local rig space.
    root = t.at("Pelvis")
    R = t.world[:, :3, :3]
    d = mul(R, t.at("Arm" + tag) - root)
    radius = length(d[:, 1:])
    old = np.arctan2(d[:, 1], d[:, 2])
    new = np.arcsin(np.clip((d[:, 1] - direction * offset) / radius, -1, 1))
    tilt = old - new
    turn = T(R) @ xr(tilt) @ R
    rise = d[:, 2] - radius * np.cos(new)
    step = np.array([0, direction * offset, 0])
    feet, mats = {}, {}
    for s in (".L", ".R"):
        loc, mats[s] = shoe(t, s)
        feet[s] = loc + step
    v = mul(T(R), step)
    original = {name: t.at(name) for name in ("Arm" + other, "Forearm" + other, "Wrist" + other)}
    t.world = t.world.copy()
    t.world[:, :3, 3] += step
    t.place("Pelvis", turn @ t.R["Pelvis"], root + mul(T(R), vec(0, 0, rise)))
    for name in t.parents:
        if name == "Pelvis":
            continue
        if name in ("Lumbar", "Chest", "Clavicle.L", "Clavicle.R"):
            t.place(name, turn @ t.R[name])
        else:
            t.place(name, t.R[name])
    # Keep the unladen hand resting at precisely the old table height.
    upper, fore, twist, wrist = (k + other for k in ("Arm", "Forearm", "Twist", "Wrist"))
    sh = t.at(upper)
    el = original[fore]
    w = original[wrist] - v
    arm = el - original[upper]
    low = original[wrist] - el
    e = hinge(sh, w, t.L(upper), length(low), arm)
    t.place(upper, aim(arm, e - sh) @ t.R[upper])
    for name in (fore, twist):
        t.place(name, aim(low, w - e) @ t.R[name])
    for name in t.parents:
        if name.endswith(other) and name.startswith(("Finger", "Wrist")):
            t.place(name, t.R[name])
    t.props[tag] = t.props[tag].copy()
    t.props[tag][:, :3, 3] -= v
    lowering = landing(t, feet, mats)
    if abs(lowering).max() > 0.00001:
        raise ValueError(("seat reach", t.who, lowering.min()))
    if length(point(t.world, t.at("Wrist" + tag)) - target).max() > 1.0e-6:
        raise ValueError("clink wrist drift")
    if np.max(abs(t.world @ t.props[tag] - old_handle)) > 1.0e-6:
        raise ValueError("clink handle drift")
    t.seating = dict(
        back_mm=offset * 1000,
        rise_mm=round(float(rise.max()) * 1000, 2),
        tilt_deg=round(float(np.degrees(abs(tilt)).max()), 2),
    )


def behind_bar(t):
    """Lift each working forearm off the bar, fingertip by fingertip.

    The pinky approaches first. Keep its pad within millimetres of the
    lacquer, lifting the wrist and hand together by rotating at the elbow.
    The waving left arm in 03 travels behind the counter instead.
    """
    from joints import point, mul, T, dot, unit, around, lowpass

    if t.props:
        raise ValueError("Expected the empty hands of the proprietor")
    # The thickest part of the right forearm crosses the back rim.
    # Raise the elbow as well. A wrist-only solution can clear the nails
    # while the ulna is still embedded in the counter.
    sh = point(t.world, t.at("Arm.R"))
    v = point(t.world, t.at("Forearm.R")) - sh
    axis = unit(np.cross(v, [0.0, 0.0, 1.0]))
    elev = np.arctan2(v[:, 2], np.linalg.norm(v[:, :2], axis=1))
    minimum = np.arcsin(
        np.clip((PUB_BAR.top + 0.070 - sh[:, 2]) / np.linalg.norm(v, axis=1), -1.0, 1.0)
    )
    rest = 0.036 * np.logaddexp(0.0, (minimum - elev) / 0.036)
    correction = around(mul(T(t.world[:, :3, :3]), axis), rest)
    t.place("Arm.R", correction @ t.R["Arm.R"])
    linked = {"Arm.R"}
    for bone, parent in t.parents.items():
        if parent in linked:
            t.place(bone, t.R[bone])
            linked.add(bone)
    t.counter_elbow_deg = round(float(np.rad2deg(rest.max())), 3)
    t.counter = {}
    for tag in ((".R",) if t.shot == "03" else (".L", ".R")):
        elbow = point(t.world, t.at("Forearm" + tag))
        palm = point(t.world, t.at("Wrist" + tag, 1))
        axis = unit(np.cross(palm - elbow, [0.0, 0.0, 1.0]))
        demands = []
        joints = [("Wrist", 0, 0.0595 if tag == ".R" else 0.047), ("Wrist", 1, 0.037)]
        for d in range(1, 6):
            joints.extend(
                [
                    (f"Finger.{d}.1", 0, 0.023),
                    (f"Finger.{d}.2", 0, 0.017),
                    (f"Finger.{d}.3", 1, 0.0148),
                ]
            )
        for name, j, pad in joints:
            v = point(t.world, t.at(name + tag, j)) - elbow
            lever = np.cross(axis, v)[:, 2]
            r = np.hypot(lever, v[:, 2])
            target = (PUB_BAR.top + pad - elbow[:, 2]) / r
            demands.append(np.arcsin(np.clip(target, -1.0, 1.0)) - np.arctan2(v[:, 2], lever))
        need = np.maximum(0, np.max(demands, axis=0))
        lift = need.copy()
        for _ in range(6):
            lift = np.maximum(need, lowpass(lift, 3))
        if lift.max() > np.deg2rad(15):
            raise ValueError("Check the barman's reach")
        turn = around(mul(T(t.world[:, :3, :3]), axis), lift)
        for bone in t.parents:
            if bone.endswith(tag) and bone.startswith(("Forearm.", "Twist.", "Wrist.", "Finger.")):
                t.place(bone, turn @ t.R[bone])
        t.counter[tag] = round(float(np.rad2deg(lift.max())), 3)


def table_arm(t):
    """Carry the resting elbow into the reach without folding the forearm back.

    In 10 the two hands are about to clap. In 26 the elbow has much
    longer to travel. Unload it over the last breath of the wish, while
    the wrist is still turning. Directions are in world coordinates.
    """
    from joints import smooth
    from players import sweep

    if t.shot == "26":
        progress = (np.arange(1, t.F + 1) - 172) / 28.0
        return [0.51, -0.29, -0.76], 1 - smooth(progress)
    if t.shot != "10":
        raise ValueError("Unexpected elbow rest")
    dt = 0.069 if t.index % 2 else 0.123
    lift = sweep(t.u, dt * 0.49, dt + 0.137)
    return [0.626, -0.004, -0.811], 1 - smooth((lift - 0.31) / 0.54)


def park_elbow(t):
    """Give the forearm a place to rest on the rear edge of the table.

    Open the upper arm a little to the left. Transport the whole forearm
    without turning the palm. Ease out before the first clap so the actual
    two-palm contact stays at its authored location.
    """
    from joints import T, mul, unit, aim, smooth

    support, rest = table_arm(t)
    shoulder = t.at("Arm.L")
    before = unit(t.at("Forearm.L") - shoulder)
    side = mul(T(t.world[:, :3, :3]), unit(support))
    lift_back = before + rest[:, None] * (side - before)
    if t.shot == "10":
        # Follow the *outside* of the rear tabletop corner on the way
        # from the parked pose to the first clap. The hand is still open
        # here. Both palm targets are unmodified by the time of contact.
        ticks = np.arange(t.F) + 1
        ease = smooth((ticks - 34) / 6) * smooth((48 - ticks) / 7)
        rear = mul(T(t.world[:, :3, :3]), [0.0, 1.0, 0.0])
        lift_back = unit(lift_back) + (0.041 * ease / t.L("Arm.L"))[:, None] * rear
    after = unit(lift_back)
    t.place("Arm.L", aim(before, after) @ t.R["Arm.L"])
    linked = {"Arm.L"}
    for bone, parent in t.parents.items():
        if parent in linked:
            t.place(bone, t.R[bone])
            linked.add(bone)


def serve(t):
    """Bend from the hips as the platter advances, leaving both hands locked.

    The serving insert follows the tray with the two shoulders. In that
    coordinate system the feet used to follow it under the table as well.
    Rotate the trunk around the common shoulder line. Place both shoes on
    the floor and solve the knees with the feet slightly staggered.
    """
    from joints import T, mul, point, length, xr, zr
    from sweep_gait import landing, shoe
    from players import pulse

    sides = (".L", ".R")
    if t.props:
        raise ValueError("Expected the two-handed tray")
    targets = {s: point(t.world, t.at("Wrist" + s)) for s in sides}
    pivots = [point(t.world, t.at("Arm" + s)) for s in sides]
    centre = sum(pivots) * 0.5
    if np.max(abs((pivots[0] - pivots[1])[:, 1:])) > 1.0e-7:
        raise ValueError("Shoulder line moved off the tray axis")
    base = point(t.world, t.at("Pelvis"))
    R = t.world[:, :3, :3]
    d = centre - base
    radius = length(d[:, 1:])
    # Lower the centre of mass a little as the plate comes to rest.
    z = 0.743 - 0.009 * pulse(t.u, 0.104, 0.210, 0.247, 0.356)
    angle = np.arccos(np.clip((centre[:, 2] - z) / radius, -1, 1)) - np.arctan2(d[:, 1], d[:, 2])
    turn = xr(-angle)
    lift = T(R) @ turn @ R
    root = centre - mul(turn, d)
    t.place("Pelvis", lift @ t.R["Pelvis"], t.tolocal(root))
    for bone in t.parents:
        if bone == "Pelvis":
            continue
        tilt = bone in ("Lumbar", "Chest", "Clavicle.L", "Clavicle.R")
        t.place(bone, lift @ t.R[bone] if tilt else t.R[bone])
    marks, axes = {}, {}
    for s, x, y, q in ((".L", -0.170, -0.921, 0.144), (".R", 0.17, -0.985, -0.155)):
        # This shoe has a single rubber outsole, with its ground datum
        # defined by the rest foot, unlike the dress shoes' stacked heel.
        height = t.rest["Foot" + s][0][2] + 0.00038
        marks[s] = np.tile([x, y, height], (t.F, 1))
        axes[s] = np.broadcast_to(zr(np.pi + q), (t.F, 3, 3))
    lowered = landing(t, marks, axes)
    if np.max(abs(lowered)) > 1.0e-7:
        raise ValueError(
            ("Unreachable service posture", lowered.min(), lowered.argmin(), root[lowered.argmin()])
        )
    error = max(length(point(t.world, t.at("Wrist" + s)) - targets[s]).max() for s in sides)
    if error > 1.0e-7:
        raise ValueError("Shifted tray")
    t.service = dict(
        max_lean_deg=round(float(np.degrees(angle.max())), 3),
        shoes_fixed_mm=round(
            1e3 * max(float(length(shoe(t, s)[0] - marks[s]).max()) for s in sides), 6
        ),
        wrist_shift_mm=round(1e3 * float(error), 6),
    )


def plan(t):
    """Re-seat the diners before building chairs, lighting or camera marks."""
    if t.shot == "04" and t.who == "Lead":
        from sweep_desk import release

        release(t)
        return
    if t.shot == "10" and t.who == "Host":
        serve(t)
        return
    if t.who == "Host" and t.shot in ("03", "11", "21", "28a"):
        from sweep_sleeve import first_fitting

        if t.shot != "21" or not first_fitting:
            behind_bar(t)
        return
    if t.shot in ("10", "26") and t.who == "Senior":
        park_elbow(t)
    if t.shot == "08" and t.who == "Host":
        # Keep the empty right hand behind the polished counter. The left
        # hand and the towel retain their shared contact trajectory.
        from joints import vec

        t.solve_arm(
            -1,
            t.at("Arm.R") + vec(-0.098, -0.069 - 0.041 * np.cos(12 * t.u), -0.335),
            direction=[-0.193, -0.354, -0.903],
            roll=-12,
            pole=[-0.519, 0.248, -0.71],
            open_hand=True,
        )
    if t.shot not in PUB or t.shot == "21":
        return
    if t.shot in ("11", "28a"):
        return toast(t)
    if t.who == "Host":
        return
    gap = {"Senior": 0.126, "Junior": 0.053, "Bob": 0.134, "Pony": 0.096}.get(t.who, 0.0)
    if t.shot == "27" and t.who == "Pony":
        gap = 0.042
    if t.seated and gap:
        t.world = t.world.copy()
        t.world[:, 1, 3] += gap * SIDES[t.who]
    if t.shot == "10":
        from sweep_spacing import seat

        seat(t)


def neckline_piece(key, who, shot):
    if shot in ("11", "28a") and who in ("Junior", "Senior"):
        # The seated chest retreats at the table lip. Carry the clavicular
        # patch, folded collar and tie knot with it. Driving only the shirt
        # pulls the fabric behind the skin when the guest bends forwards.
        if key.startswith("Throat and collarbones"):
            return "sternum"
        if key.startswith(
            ("Half Windsor", "Turn down collar", "Double fold", "Collar roll", "Collar stand")
        ):
            return "chest"
        if key.startswith(("Button stand", "Pearl button")):
            return "inside"
    return None


def classify(name, who, shot):
    # Trim and turnbacks ride with their parent pieces. Never move a grip,
    # a finger, or a glass to make the clothing pass the table test.
    key = name.removeprefix("Lining | ").split(" | ")[0]
    if zone := neckline_piece(key, who, shot):
        return zone
    if who == "Host" and key.startswith(
        ("Pocket binding", "Loop.", "Lockstitch", "Rolled canvas", "Wrap collar")
    ):
        return "chest"
    if key.startswith(
        (
            "Trouser",
            "Front trouser",
            "Back trouser",
            "Iron crease",
            "Outseam",
            "Jetted back pocket",
            "Pocket welt",
            "Back welt",
            "Skirt lining",
        )
    ):
        return "lap"
    if key.startswith(
        (
            "Set sleeve",
            "Indigo sleeve",
            "Lantern.",
            "Bunched sleeve",
            "Smocked cuff",
            "Cuff return",
            "Barrel cuff",
            "Shirt sleeve lining",
            "Sleeve hem",
            "Sleeve seam",
            "Shirt edge",
            "Kissing button",
            "Kitchen cuff",
            "Inside turn-up",
            "Fold",
            "Watch band",
            "Watch rim",
        )
    ):
        if shot == "03" and (
            who == "Bob" and key.endswith(".L") or who == "Pony" and key.endswith(".R")
        ):
            return "chest"
        return "arm"
    if key.split(".")[0] == "Pin" or key.startswith(
        ("Leather belt", "Saddle stitch", "Bar tack", "Punch", "Belt buckle", "Keeper", "Buckle")
    ):
        # The belt and hardware turn between the shirt and coat at full reach.
        if who == "Senior" and shot in ("11", "28a"):
            return "waist"
        return "inside"
    if key.startswith(("Shirt front", "Placket", "Shirt button")):
        return "inside"
    if key.startswith(
        (
            "Coat forepart",
            "Keyhole",
            "Jinbei",
            "Cardigan",
            "Gathered blouse",
            "Front band",
            "Button",
            "Rolled lapel",
            "Pick stitch",
            "Chain stitch",
            "Brace.",
            "Waist dart",
            "Waist fastening",
            "Facing",
            "Pocket flap",
            "Welt",
            "Press",
            "Hem",
            "Apron",
            "Full apron",
            "Ribbon",
            "Centre back",
            "Turned hem",
            "Pearl",
            "Tie",
            "Blade",
            "Pocket stitch",
            "French seam",
            "Patch pocket",
            "Trouser",
            "Skirt",
            "Eight gore",
            "Waist",
            "Binding",
            "Twin needle",
            "Cord",
            "Buttons",
            "Buttonhole",
            "Tail",
            "Gore",
            "Grosgrain",
            "Pleat",
            "Purl",
            "Rib",
            "Dart",
            "Sash",
            "Tuck",
            "Edge",
            "Placket",
        )
    ):
        if key.startswith(("Skirt", "Eight gore", "Gore")) and shot in ("11", "27", "28a"):
            return "lap"
        return "chest"
    return None


# Reach behind a bar or desk and the distance of full support, in metres.
# A pouring arm crosses over the counter, the other hangs down behind
# the lip. The old 129 mm field lifted the idle cuff off the wrist.
ARM_SUPPORT = {"arm": (0.129, 0.021), "resting": (0.061, 0.006), "pour": (0.028, 0.004)}


def arm_support(shot, who):
    from sweep_listener import ACTORS

    if who == "Senior" and (shot in ("10", "26") or who in ACTORS.get(shot, ())):
        return "resting"
    if shot == "25" and who == "Lead":
        return "pour"
    return "arm"


def group(facing, zone, lining, bench=PUB_TABLE, *, over_lap=False, pre_lift=False):
    """Same post-thickness constraint for shell, lining, stitch and trim."""
    import bpy

    if zone == "waist":
        if pre_lift:
            zone = "inside"
        over_lap = True
    name = f"Table | {facing} {zone} {int(lining)} {bench.axis} {bench.top} {bench.high} {int(over_lap)}"
    if pre_lift and over_lap:
        name += " before"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    g = bpy.data.node_groups.new(name, "GeometryNodeTree")
    for io in ["INPUT", "OUTPUT"]:
        g.interface.new_socket(name="Geometry", in_out=io, socket_type="NodeSocketGeometry")
    link = g.links.new
    slots = {}

    def node(typ, *sources):
        n = g.nodes.new(typ)
        x = max([v.node.location.x + 214 for v in sources if hasattr(v, "node")] or [0])
        y = slots.get(x, 0)
        n.location = (x, y)
        slots[x] = y - 277
        return n

    def setval(pin, v):
        if hasattr(v, "node"):
            link(v, pin)
        else:
            pin.default_value = v

    def scalar(op, a, b):
        n = node("ShaderNodeMath", a, b)
        n.operation = op
        setval(n.inputs[0], a)
        setval(n.inputs[1], b)
        return n.outputs[0]

    def add(a, b):
        return scalar("ADD", a, b)

    def sub(a, b):
        return scalar("SUBTRACT", a, b)

    def mul(a, b):
        return scalar("MULTIPLY", a, b)

    def rot(v, R, inverse=False):
        n = node("ShaderNodeVectorRotate", v, R)
        n.rotation_type = "EULER_XYZ"
        n.invert = inverse
        link(v, n.inputs["Vector"])
        link(R, n.inputs["Rotation"])
        return n.outputs[0]

    def ramp(v, a, b):
        n = node("ShaderNodeMapRange", v)
        n.interpolation_type = "SMOOTHERSTEP"
        n.clamp = True
        link(v, n.inputs[0])
        n.inputs[1].default_value = a
        n.inputs[2].default_value = b
        return n.outputs[0]

    def positive(x, epsilon):
        # Soft unilateral contact. Preserve a gradient on the compressed
        # layers and avoid coincident faces at the boundary.
        hyp = scalar("SQRT", add(mul(x, x), epsilon * epsilon), 0.0)
        return mul(0.5, add(x, hyp))

    inp = node("NodeGroupInput")
    owner = node("GeometryNodeSelfObject")
    info = node("GeometryNodeObjectInfo", owner.outputs[0])
    info.transform_space = "ORIGINAL"
    link(owner.outputs[0], info.inputs["Object"])
    local = node("GeometryNodeInputPosition").outputs[0]
    R = info.outputs["Rotation"]
    offset = info.outputs["Location"]
    span = rot(local, R)
    plus = node("ShaderNodeVectorMath", span, offset)
    plus.operation = "ADD"
    link(span, plus.inputs[0])
    link(offset, plus.inputs[1])
    split = node("ShaderNodeSeparateXYZ", plus.outputs[0])
    link(plus.outputs[0], split.inputs[0])
    x, y, z = split.outputs
    if bench.axis == 0:
        x, y = y, x
    top, bottom = bench.top, bench.base
    distance = mul(facing, sub(y, bench.high if facing > 0 else bench.low))
    half = (bench.right - bench.left) * 0.5
    lateral = sub(x, (bench.right + bench.left) * 0.5)
    horizontal = ramp(scalar("ABSOLUTE", lateral, 0.0), half + 0.018, half + 0.118)
    width = sub(1.0, horizontal)
    dy = dz = 0.0
    pad = 0.0027 if lining else 0.0
    if zone in ARM_SUPPORT:
        # Horizontal load from the tabletop into the fabric. Fade to zero
        # clear of the corner. The elbow IK limits pressure before this.
        # A resting elbow behind the actual edge has room to round
        # underneath. A broad stop pushes the back of a sleeve through it.
        near = ramp(distance, *ARM_SUPPORT[zone])
        over = ramp(z, bottom - 0.228, bottom - 0.033)
        dz = mul(mul(near, over), positive(sub(top + 0.0047 + pad, z), 0.007))
    elif zone == "lap":
        near = ramp(distance, 0.174, 0.014)
        dz = mul(mul(near, -1.0), positive(sub(z, bottom - 0.0048 - pad), 0.014))
    else:
        # Compression from the back edge decays into both the chest
        # and the lap. Do not project the chest onto the tabletop.
        # Give the belt loop a softer turn between shell and shirt. A tight
        # planar projection crushes the leather thickness along the edge.
        depth = (0.018 if zone == "inside" else 0.006) + pad
        if zone == "sternum":
            # Ease the covered part another 18 mm behind the shirt. The
            # existing upper falloff leaves the neck at the jaw untouched.
            depth = 0.036
        if zone == "waist":
            depth = add(0.010, mul(0.005, ramp(distance, -0.103, -0.038)))
        height = z
        if over_lap:
            # Where the front folds back over the thigh, the table edge
            # alone would project both layers into the trouser surface.
            near = ramp(distance, 0.147, 0.041)
            front = ramp(z, bottom - 0.225, bottom - 0.055)
            dz = mul(mul(near, front), positive(sub(bottom + 0.015 - pad, z), 0.009))
            # A lifted belt may start below the lip yet finish level with the table.
            # Resolve the edge against its new height, including the lateral fade.
            if not pre_lift:  # Only the diagnostic section replays the earlier order.
                height = add(z, mul(width, dz))
        contact = mul(
            ramp(height, bottom - 0.148, bottom - 0.016),
            ramp(height, top + 0.202, top + 0.017),
        )
        dy = mul(mul(facing, contact), positive(sub(depth, distance), 0.016))
    v = node("ShaderNodeCombineXYZ", dy, dz, width)
    if dy != 0.0:
        setval(v.inputs[bench.axis], mul(width, dy))
    if dz != 0.0:
        setval(v.inputs[2], mul(width, dz))
    calc = rot(v.outputs[0], R, True)
    shift = node("GeometryNodeSetPosition", calc)
    link(inp.outputs[0], shift.inputs[0])
    link(calc, shift.inputs["Offset"])
    out = node("NodeGroupOutput", shift.outputs[0])
    link(shift.outputs[0], out.inputs[0])
    return g


def guard(a):
    from sweep_lap import active

    t = a.take
    contact = surface(t)
    if not contact:
        return
    bench, sign = contact
    for ob in a.rig.children:
        if ob.type != "MESH" or ob.hide_render:
            continue
        zone = classify(ob.name, a.who, t.shot)
        if zone is None:
            continue
        if t.shot == "21" and t.who not in ("Pony", "Bob"):
            continue
        if zone == "arm":
            zone = arm_support(t.shot, t.who)
        if t.shot == "21" and zone == "lap":
            zone = "chest"
        mod = ob.modifiers.new("Izakaya | table clearance", "NODES")
        mod.node_group = group(
            sign,
            zone,
            ob.name.startswith("Lining | "),
            bench,
            over_lap=active(t) and zone in ("chest", "inside"),
        )
