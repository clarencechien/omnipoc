"""Check the shirt inside Senior's jacket, independently of the arm.

Use sweep_sections.py --shirt in Blender. The sample follows the shirt's
material coordinates, including portions of the seam the camera cannot see.
A candidate is a vertex of a shirt triangle crossing one of three jacket
surfaces. An uncovered candidate is a request for inspection, not a visible
pixel in a composited frame.
"""

from pathlib import Path
import json
import numpy as np

from joints import smooth, unit

# These views are relative to the upper torso. The sign reflects across
# the placket. Check across the same armhole from above and below.
VIEWS = (
    (0, -1, 0),
    (0.69, -0.78, 0),
    (0.92, -0.33, 0.04),
    (1, 0.12, 0.11),
    (1, -0.17, 0.45),
    (0.81, -0.64, -0.26),
)
COAT = ("Coat forepart", "Set sleeve", "Rolled lapel")
ATTRIBUTE = "inside_shirt_rest"


def clavicle(base, grid):
    """Taper the hidden lower left edge into the shirt under the raised arm.

    Keep the neck, centre of the open V and right side fixed. Use the cloth
    designer's longitudinal coordinate so this follows a turn of the head.
    """
    rows, cols = grid
    if rows != 61 or len(base) != rows * cols:
        raise ValueError("Unexpected clavicular rings")
    u = np.repeat(np.linspace(0.0, 1.0, rows), cols)
    taper = smooth((u - 0.708) / 0.263) * smooth((base[:, 0] - 0.042) / 0.063)
    return base + taper[:, None] * [-0.026, 0.013, 0.0]


def under_yoke(a):
    (ob,) = (
        o
        for o in a.rig.children
        if o.type == "MESH" and o.name.startswith("Throat and collarbones")
    )
    q = np.empty((len(ob.data.vertices), 3), "f")
    ob.data.vertices.foreach_get("co", q.ravel())
    if not ob.data.shape_keys:
        ob.shape_key_add(name="Basis", from_mix=False)
    p = clavicle(q, a.collar_surface.shape[:2])
    shape = ob.shape_key_add(name="Clavicle under poplin", from_mix=False)
    shape.data.foreach_set("co", p.astype("f").ravel())
    shape.value = 1.0
    ob.data.update()


def underlap(base, *, inside=False):
    """Turn 8 mm of the leading sleeve edge under the jacket opening.

    The two independently smoothed edges can part in projection even
    with a common sewing line on the coarse grid. Continue each column
    along its own tangent. Leave the rest of the sleeve untouched.
    """
    if base.ndim != 3 or base.shape[0] < 5 or base.shape[2] != 3:
        raise ValueError("Expected the sleeve pattern in rings")
    axis = base[0] - base[2]
    if np.any(np.linalg.norm(axis, axis=1) < 1.0e-6):
        raise ValueError("Collapsed sleeve columns")
    fade = smooth(1.0 - np.arange(len(base)) / 4.0)
    move = 0.008 * fade[:, None, None] * unit(axis)
    if inside:
        # The sleeve is laid out from -pi in equal angular steps. Keep
        # the crown flush on the silhouette when both palms come together.
        phi = np.arange(base.shape[1]) * (2 * np.pi / base.shape[1]) - np.pi
        move *= smooth((0.65 - np.sin(phi)) / 0.77)[None, :, None]
    return base + move


def turn_edge(ob, grid, *, inside=False):
    q = np.empty((len(ob.data.vertices), 3), "f")
    ob.data.vertices.foreach_get("co", q.ravel())
    if not ob.data.shape_keys:
        ob.shape_key_add(name="Basis", from_mix=False)
    key = ob.shape_key_add(name="Turned allowance", from_mix=False)
    key.data.foreach_set("co", underlap(q.reshape(*grid, 3), inside=inside).astype("f").ravel())
    key.value = 1.0
    ob.data.update()


def left_yoke(base, chest, *, resting=False):
    """Fit the junior diner's shirt under the left sleeve at rest or reaching.

    Work in rest coordinates, before the armature. The front, lining and
    seam share the easing. The untouched strip at the centre holds the
    open placket, and the back retains its length across the shoulders.
    """
    x, y, z = (base - chest).T
    ease = smooth((x - 0.045) / 0.092) * smooth((z - 0.014) / 0.14) * smooth((0.14 - y) / 0.09)
    # With his elbow at the table the collar stands higher. Pulling the
    # yoke down as far as the clink exposes the base of the neck.
    offsets = [-0.029, 0.008, 0.0] if resting else [-0.039, 0.030, -0.017]
    return base + ease[:, None] * offsets


LAB_REVISION = "coat over poplin v1"


def lab_yoke(base, chest):
    """Gently take in both front armscyes underneath the white coat.

    The right palm turns upward while the other arm carries the paper.
    Hold the placket, collar and sides of the hem. Move the facing and
    lining together before the shoulder joints take the new shape.
    """
    x, y, z = (base - chest).T
    fold = (
        smooth((np.abs(x) - 0.062) / 0.109)
        * smooth((0.224 - np.abs(y)) / 0.085)
        * smooth((z - 0.016) / 0.086)
        * smooth((0.29 - z) / 0.082)
    )
    p = base.copy()
    p[:, 0] -= np.sign(x) * fold * 0.014
    p[:, 1] -= np.tanh(y / 0.081) * fold * 0.016
    return p


def right_tuck(base, chest, *, clink=False):
    """Take in the shirt around the rear of the right lapel only.

    A lateral tuck alone leaves a ridge when the arm goes forward. The
    depth correction changes sign continuously along the side of the rib
    cage so that the front and back do not fold across one another.
    """
    x, y, z = (base - chest).T
    band = (
        smooth((-x - 0.062) / 0.114)
        * smooth((0.227 - abs(y)) / 0.107)
        * smooth((z - 0.016) / 0.089)
        * smooth((0.290 - z) / 0.085)
    )
    p = base.copy()
    depth = 0.033 if clink else 0.039
    p[:, 0] += 0.041 * band
    p[:, 1] -= np.tanh(y / 0.081) * depth * band
    if clink:
        # The glass reaches farther past the lapel. Let the outside seam
        # ride up behind the shoulder. A wider purely lateral adjustment
        # would fold the shirt across itself at the edge of the rib cage.
        notch = band * smooth((-x - 0.095) / 0.105)
        p[:, 0] += 0.024 * band * smooth((-x - 0.170) / 0.067)
        p[:, 1] += 0.018 * notch
        p[:, 2] += 0.043 * notch
    return p


BOARD_MM = 1.0
BOARD_CENTER = np.array([0.21663, -0.03208, 0.11807])


def board_tuck(base, chest):
    """Draw both layers in at the free arm's seam during the turn.

    The exposed shirt sample at frame 84 is on the side of the chest.
    Taper the intake in pattern space so the collar, tie and raised
    right arm do not follow it. No frame switch at the target pose.
    """
    rel = base - chest - BOARD_CENTER
    radial = np.linalg.norm(rel / [0.052, 0.062, 0.051], axis=1)
    return (BOARD_MM * 0.001) * smooth(1.0 - radial)


def mark(actor):
    if actor.who != "Senior":
        raise ValueError("This shirt region is calibrated on Senior")
    pairs = {}
    for tag in (".R", ".L"):

        def surface(name):
            found = [
                ob
                for ob in actor.rig.children
                if ob.type == "MESH" and not ob.hide_render and ob.name.startswith(name + tag)
            ]
            if len(found) != 1:
                raise ValueError((actor.take.shot, name, tag, len(found)))
            return found[0]

        ob = surface("Shirt front")
        mesh = ob.data
        xyz = np.empty((len(mesh.vertices), 3), "f")
        mesh.vertices.foreach_get("co", xyz.ravel())
        coord = mesh.attributes.new(ATTRIBUTE, "FLOAT_VECTOR", "POINT")
        relative = xyz - actor.take.rest["Chest"][0]
        coord.data.foreach_set("vector", relative.astype("f").ravel())
        mesh.update()
        pairs[tag] = ob, [surface(name) for name in COAT]
    return pairs


def inspect(actor, pairs, graph, tick):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    rotation = actor.take.R["Chest"][tick - 1]
    result = {}
    for tag, (front, cover) in pairs.items():
        sign = -1 if tag == ".R" else 1
        directions = [Vector(rotation @ unit((sign * x, y, z))) for x, y, z in VIEWS]
        shirt = front.evaluated_get(graph)
        if any(
            not np.allclose(obj.evaluated_get(graph).matrix_world, shirt.matrix_world)
            for obj in cover
        ):
            raise ValueError("Convert shirt and coat to one local coordinate frame")
        shell = BVHTree.FromObject(front, graph)
        layers = [BVHTree.FromObject(obj, graph) for obj in cover]
        mesh = shirt.data
        points = {
            v
            for bvh in layers
            for _, triangle in bvh.overlap(shell)
            for v in mesh.polygons[triangle].vertices
        }
        rest = mesh.attributes[ATTRIBUTE].data
        candidates = 0
        exposed = 0
        for v in points:
            x, _, z = rest[v].vector
            # Exclude the V at the tie, the collar and the open lower jacket.
            if sign * x <= 0.108 or not 0.016 < z < 0.276:
                continue
            candidates += 1
            point = mesh.vertices[v]
            for ray in directions:
                if ray.dot(point.normal) <= 0.01:
                    continue
                if not any(tree.ray_cast(point.co, ray, 0.5)[0] is not None for tree in layers):
                    exposed += 1
                    break
        result[tag] = {"tested": candidates, "uncovered": exposed}
    return result


def summary(rows, frames):
    if [r["tick"] for r in rows] != list(range(1, frames + 1)) or frames < 1:
        raise ValueError("Check shirt at every edit tick, starting at 1")
    result = {}
    for tag in (".R", ".L"):
        sides = [r["shirt"][tag] for r in rows]
        if not all(0 <= s["uncovered"] <= s["tested"] for s in sides):
            raise ValueError("Impossible shirt exposure count")
        result[tag] = dict(
            tested=sum(s["tested"] for s in sides),
            review=[[i, s["uncovered"]] for i, s in enumerate(sides, 1) if s["uncovered"]],
        )
    return dict(frames=frames, sides=result)


def report(scans):
    """A full row count alone cannot distinguish edit ticks from rig ticks."""
    from score import LENGTH
    from sweep_clink import check_clock

    reports = {}
    for data in scans:
        k = data["shot"]
        if data["actor"] != "Senior" or k in reports:
            raise ValueError(("Check shirt scan", k, data["actor"]))
        check_clock(data, data["samples"])
        reports[k] = dict(keys=data["samples"], **summary(data["results"], LENGTH[k]))
    return reports


if __name__ == "__main__":
    import argparse
    from sweep_clink import read

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("scans", type=Path, nargs="+")
    cli.add_argument(
        "--previous",
        type=Path,
        nargs="+",
        default=[],
        help="Optional earlier fitting at the same shutter times",
    )
    args = cli.parse_args()
    reports = report(map(read, args.scans))
    previous = report(map(read, args.previous))
    if any(k not in reports or reports[k]["keys"] != row["keys"] for k, row in previous.items()):
        raise ValueError("Previous scan has a different source clock")
    with args.output.open("x") as f:
        json.dump(
            dict(actor="Senior", directions=VIEWS, surfaces=COAT, shots=reports, previous=previous),
            f,
            indent=2,
            allow_nan=False,
        )
        f.write("\n")
    if any(arm["review"] for shot in reports.values() for arm in shot["sides"].values()):
        raise ValueError("Inspect the listed shirt ticks")
