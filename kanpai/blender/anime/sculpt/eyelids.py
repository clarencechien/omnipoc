"""Globe, limbus, corneal highlights and lid arcs for the portrait rigs.

All surfacing is authored in the same design-space coordinates as portrait.py.
A Transform on the parent accounts for the angle of the temple. Each globe
rotates inside it. Each lid slides over the fixed envelope of that sphere.
"""

from math import pi
import bpy
import numpy as np

CX, CY, CZ, R = 24.75, 681.65, 142.88, 18.5
SLOPE = 0.137
cast = "Lead"


def socket(x, row, skull):
    # Ensure clearance under the opening, with a fat pad at the lateral canthus.
    u = np.abs(x) - CX
    v = row - CZ
    room = {"Bob": 1.12, "Pony": 1.11, "Junior": 1.07, "Host": 1.035}.get(cast, 1)
    q = np.hypot(u / (14.3 * room), v / (10.8 * room))
    a = np.clip((q - 0.97) / 0.39, 0, 1)
    clearance = CY + np.sqrt(np.maximum(0, (R - 1.15) ** 2 - u * u - v * v)) - SLOPE * u
    return skull + (1 - a * a * (3 - 2 * a)) * np.minimum(0, clearance - skull)


def build(s, kit, controls):
    panel, material, color, blend, smoothstep, front, world = kit
    side = "L" if s == 1 else "R"
    name = "Eye." + side
    globe = material("Sclera." + side, "f3dccc", 0.34, 0.15)
    iris = material("Amber." + side, "65321c", 0.36, 0.095, True)
    lid = material("Lid." + side, "ffbc89", 0.54, 0.16, True, 0.065)
    cilia = material("Lash." + side, "321814", 0.54, 0.11)
    glint = material("Glint." + side, "fff5e3", 0.2, 0.1, False, 0, 1.85)
    # The shear is constant, upstream of eye rotations.
    # Use a pair of rotated and scaled transforms (Blender TRS) to store it.
    shear = np.eye(3)
    shear[1, 0] = s * SLOPE
    U, D, V = np.linalg.svd(shear)
    if np.linalg.det(U) < 0:
        U[:, 0] *= -1
        V[0] *= -1
    from mathutils import Matrix

    base = bpy.data.objects.new("Orbit." + side, None)
    bpy.context.scene.collection.objects.link(base)
    base.location = world((s * CX, CY, CZ))
    base.scale = D
    base.rotation_euler = Matrix(U).to_euler()
    base.empty_display_size = 0.045
    basis = bpy.data.objects.new("Axes." + side, None)
    bpy.context.scene.collection.objects.link(basis)
    basis.empty_display_size = 0.045
    basis.parent = base
    basis.rotation_euler = Matrix(V).to_euler()
    eye = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(eye)
    eye.empty_display_size = 0.09
    eye.parent = basis
    eye.rotation_mode = "XYZ"

    def connect(obj, prop, index, ctrl, formula):
        driver = (
            obj.driver_add(prop, index).driver if index is not None else obj.driver_add(prop).driver
        )
        var = driver.variables.new()
        var.name = "p"
        var.targets[0].id = controls
        var.targets[0].data_path = '["' + ctrl + '"]'
        driver.expression = formula

    connect(eye, "rotation_euler", 2, "look_x", f"p*0.30 - {s*.084}")
    connect(eye, "rotation_euler", 0, "look_up", "-p*0.21-0.017")
    # Iris coordinates are intrinsic to the rotatable eye.
    theta = np.linspace(0, 2 * pi, 88, endpoint=False)[None, :]

    def surface(angle, radius):
        x = radius * np.sin(angle) * np.cos(theta)
        z = radius * np.sin(angle) * np.sin(theta)
        d = radius * np.cos(angle) + np.zeros_like(x)
        return np.stack((x, d + 625, z + 142), -1)

    part = panel(
        "Globe." + side,
        surface(np.linspace(0.002, pi - 0.002, 50)[:, None], R),
        globe,
        caps=True,
        smooth=1,
    )
    part.parent = eye
    rho = np.r_[
        0.025,
        np.linspace(1, 4.7, 5),
        4.95,
        5.05,
        5.2,
        5.4,
        5.8,
        6.4,
        6.9,
        7.3,
        7.6,
        7.84,
        8,
        8.13,
        8.18,
    ][:, None]
    z = rho * np.sin(theta)
    stria = 0.08 * np.sin(theta * 33 + rho * 0.78) + 0.05 * np.sin(theta * 29 - rho * 0.92)
    amber = blend(
        color("341609"), color("763814"), np.clip(0.135 + 0.8 * smoothstep((z + 5) / 12) + stria, 0, 1)
    )
    pigment = blend(amber, color("26110d"), smoothstep((rho - 6.4) / 1.5))
    pigment = blend(pigment, color("0d0606"), 1 - smoothstep((rho - 4.95) / 0.37))
    shell = R + 0.08 + 0.55 * (1 - (rho / 8.2) ** 2)
    magnification = {"Junior": 1.095, "Bob": 1.154, "Pony": 1.145, "Host": 1.07}.get(cast, 1)
    part = panel(
        "Iris and pupil." + side,
        surface(np.arcsin(rho * magnification / shell), shell),
        iris,
        tint=pigment,
        smooth=1,
    )
    part.parent = eye
    for x, z, size in [(2.78, -3.33, 1.27), (-3.8, 3.7, 0.33)]:
        x *= magnification
        z *= magnification
        size *= magnification
        rr = np.hypot(x, z) / magnification
        depth = np.sqrt((R + 0.08 + 0.55 * (1 - (rr / 8.2) ** 2)) ** 2 - (rr * magnification) ** 2)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10)
        g = bpy.context.object
        g.name = "Catchlight." + side
        g.parent = eye
        g.data.materials.append(glint)
        g.location = (x * 0.01, -depth * 0.01, -z * 0.01)
        g.scale = (size * 0.01, 0.005, size * 0.01)
    # Both lids are sections of the same orbit. Intermediate shapes follow
    # the corneal bulge during a blink, instead of cutting through the globe.
    a = np.linspace(0, pi, 59)

    def contours(shut, upper):
        st = np.sin(a)
        ct = np.cos(a)
        u = {"Junior": 14.35, "Pony": 14.76, "Bob": 14.85, "Host": 14.1}.get(cast, 13.55) * ct
        line = 1.22 - 0.52 * ct
        if cast in ("Bob", "Pony"):
            line -= 1.03 * ct
        elif cast in ("Senior", "Host"):
            line += 0.9 * ct
        if upper:
            h = line - st * (9.78 + 1.01 * st + 0.17 * ct)
        else:
            h = line + st * (7.75 - 1.57 * st + 0.3 * ct)
        height = {"Junior": 1.11, "Bob": 1.235, "Pony": 1.188, "Senior": 0.68, "Host": 0.85}.get(
            cast, 1
        )
        h = line + (h - line) * height
        if cast == "Senior":
            h -= 1.15 * st
        h += (line + st * 1.55 - h) * shut
        direction = -1 if upper else 1
        sweep = []
        paint = []
        edge = []
        for t in [0, 0.021, 0.062, 0.115, 0.185, 0.31, 0.44, 0.57, 0.72, 0.86, 1]:
            x = CX + u + ct * 8.7 * t
            r = CZ + h * (1 - t) + t * (line + direction * (18 if upper else 16.8) * st)
            radius = np.sqrt(np.maximum(0, (R + 0.15) ** 2 - (x - CX) ** 2 - (r - CZ) ** 2))
            ball = CY + radius - SLOPE * (x - CX)
            skull = front(x, r)
            d = ball + 0.43 + 0.58 * shut
            pad = (0.74 if upper else 0.38) * np.exp(-(((t - 0.18) / 0.175) ** 2))
            d = 0.5 * (d + skull + np.sqrt((d - skull) ** 2 + 4.4)) + pad * st
            # Drape over the socket, then turn the edge under the cheek.
            fade = smoothstep((t - 0.53) / 0.435)
            d = d * (1 - fade) + (skull - 0.78) * fade
            d = np.maximum(d, ball + 0.46)
            sweep.append(np.stack([s * x, d, r], -1))
            rim = color("ee9671" if upper else "f5a574")
            paint.append(blend(rim, color("f2a476"), smoothstep((t + 0.04) / 0.48) + np.zeros_like(x)))
            if t == 0 and upper:
                for w in [-0.56, -0.18, 0.4, 1.08, 1.73]:
                    thick = (0.18 + np.maximum(st, 0) ** 0.61 * (1.03 + 0.43 * ct)) * (1 - shut * 0.34)
                    if cast in ("Bob", "Pony"):
                        thick *= 1.35 + 0.23 * ct
                    edge.append(
                        np.stack((s * x, d + 0.46 + 0.42 * np.exp(-w * w) * st, r - thick * w), -1)
                    )
        return np.array(sweep), np.array(edge), np.array(paint)

    def animated(name, grids, mat, paint=None):
        ob = panel(name + "." + side, grids[0], mat, False, tint=paint, smooth=1)
        ob.shape_key_add(name="Open")
        steps = len(grids) - 1
        for n, grid in enumerate(grids[1:], 1):
            k = ob.shape_key_add(name="Closed %d" % n)
            pts = np.array([world(v) for v in grid.reshape(-1, 3)], "f")
            k.data.foreach_set("co", pts.ravel())
            connect(k, "value", None, "blink", f"max(0,1-abs({steps}*p-{n}))")
        return ob

    for upper in (True, False):
        grids, strips, colors = zip(*[contours(t, upper) for t in np.linspace(0, 1, 7)])
        animated("Upper lid" if upper else "Lower lid", grids, lid, colors[0])
        if upper:
            animated("Lash line", strips, cilia)
            if cast in ("Pony", "Bob"):
                # Lash roots are sampled from the *moving* liner. A static
                # fan at the corner separates from the upper lid in profile.
                for index in [4, 8, 12, 16]:

                    def plume(strip):
                        root = strip[2, index]
                        length = 6.6 - index * 0.15
                        path = []
                        for t in [0, 0.17, 0.45, 0.78, 1.0]:
                            pos = root + np.array([s * length * t, 2.52 * t, -1.77 * t - 2.17 * t * t])
                            path.append([pos + [0, 0.21, -v * (1.22 - 0.98 * t)] for v in [-1, 0, 1]])
                        return np.array(path)

                    animated("Outer lash", [plume(strip) for strip in strips], cilia)
