"""Ortho inspection of an actual posed skeleton from the same three views as the art."""

import sys, bpy
from pathlib import Path
from math import pi
from mathutils import Vector, Matrix

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D)]
from studio import clear, configure, expressions, point, lamp, shoot, key
from actor import Actor


def runway(s, actor):
    c = actor.block
    z = c.height * 0.567

    def box(label, p, strength, size, color, at=z):
        lamp(s, label, p, (0, 0, at), strength, size, color)

    box("Softbox", (0.964, -1.95, 2.634), 198, (1.21, 1.72), (1.0, 0.879, 0.806), 1.082)
    box("Return", (-0.87, -1.594, 1.07), 43, (0.911, 1.51), (1.0, 0.788, 0.62))
    box("Outline", (-0.779, 0.646, 1.681), 359, (0.214, 1.895), (1.0, 0.618, 0.365))
    box("Kicker", (0.788, 1.15, 1.663), 126, (0.287, 2.14), (1.0, 0.761, 0.592))
    box("Crown", (0.12, 0.4, 2.66), 19, 0.817, (0.868, 0.773, 1.0), 1.48)
    box("Strip", (-1.3, -0.068, 1.84), 53, (0.165, 1.96), (1.0, 0.92, 0.894), 1.543)
    box("Foot bounce", (-0.12, -0.74, 0.096), 10, (1.114, 0.46), (1.0, 0.769, 0.62), 0.42)


def frames(s, a, where, scale, samples=24, only_skin=False):
    c = a.block
    mom = a.who
    w = 548 if a.senior or a.host else 422
    h = 1199 if mom in ("Lead", "Junior") else 1024
    k = c.wrist[2]
    elev = 0.0
    name = where
    opts = where.split(":")
    place = opts[0]
    view = float(opts[1]) if len(opts) > 1 else 0
    if place in ("soft", "open", "laugh", "o", "joy", "closed"):
        x, d, z, w, h = -29 * c.zoom, 0, c.eye + 37 * c.zoom, 523 * c.zoom, 523 * c.zoom
        if mom == "Pony":
            x = -35.9 * c.zoom
            z += 9.34 * c.zoom
            w = h = 512 * c.zoom
        if place == "laugh":
            x += 1.23 * c.zoom
            view -= 5.4
            w = h = (482.0 if mom == "Pony" else 493.0) * c.zoom
        expr = place
    elif place == "cast":
        view, expr, twist, lift, nudge, w = {
            "Lead": (-12, "soft", -10, -7, -14, 421),
            "Junior": (-14, "open", -15, -12, -9, 474),
            "Senior": (-19, "laugh", -10, -8, -18, 385),
            "Host": (-21, "joy", -13, -11, -2, 398),
            "Bob": (-24.7, "soft", -13.8, -7.4, -16, 479),
            "Pony": (-20.8, "open", -15.8, -14.2, -20, 484),
        }[mom]
        x, d, z = nudge * c.zoom, 0, c.eye + 54 * c.zoom
        z += dict(Lead=-9, Junior=-21, Senior=-9, Host=6, Bob=-15, Pony=-2)[mom] * c.zoom
        w = h = w * c.zoom
    elif place in ("hand", "palm"):
        x, d, z, w, h = c.wrist[0], c.wrist[1], k + 33, 164, 202
        if place == "palm":
            view = -118.0
        expr = "soft"
    elif place == "leg":
        x, d, z, w, h = 0, 0, 843, 232, 379
        expr = "soft"
    elif place == "neck":
        x, d, z, w, h = 0, 0, c.nape[2] + 49, 332, 273
        expr = "soft"
    elif place == "chest":
        x, d, z, w, h = 0, 0, c.chest[2] + 44, 437, 406
        expr = "soft"
    elif place == "coat":
        x, d, z, w, h = 0, 0, c.chest[2] + 104, 513, 518
        expr = "soft"
    elif place == "shoe":
        x, d, z, w, h = 0, 44, c.floor - 61, 334, 193
        expr = "soft"
    elif place == "waist":
        x, d, z, w, h = 0, 0, c.waist[2] + 67, 436, 367
        expr = "soft"
    else:
        x, d = 0, 0
        z = h / 2
        expr = "soft"
        if place == "back":
            view = 180
        elif place == "side":
            view = -90
        elif place == "angle":
            view = -36
        elif place == "upper":
            z = c.shoulder[2] + 37
            h = c.shoulder[2] * 2 + 45
    if a.ctrl:
        pb = a.rig.pose.bones["Skull"]
        swing = Matrix.Identity(3)
        if place == "laugh":
            swing = Matrix.Rotation(-0.178 if a.who == "Pony" else -0.155, 3, "Y") @ Matrix.Rotation(
                -0.148 if a.who == "Pony" else -0.124, 3, "X"
            )
        if place == "cast":
            twirl = {"Bob": 27, "Pony": 28, "Junior": 20, "Lead": 30, "Senior": 23, "Host": 30}[mom]
            swing = (
                Matrix.Rotation(-twirl * pi / 180, 3, "Z")
                @ Matrix.Rotation(twist * pi / 180, 3, "Y")
                @ Matrix.Rotation(lift * pi / 180, 3, "X")
            )
            view -= twirl
        # A relaxed lift through the clavicle on the near side. Reset it
        # for orthographic turnarounds, which are measured at bind pose.
        tilt = Matrix.Identity(3)
        if place == "laugh":
            tilt = Matrix.Rotation(0.057, 3, "Y")
        if place == "cast":
            angle = {"Pony": 0.171, "Bob": 0.13, "Junior": 0.121, "Host": 0.046, "Lead": 0.074}.get(
                mom, 0.019
            )
            tilt = Matrix.Rotation(angle, 3, "Y") @ Matrix.Rotation(-0.016, 3, "X")
        body = a.rig.pose.bones["Chest"]
        rest = body.bone.matrix_local.to_3x3()
        body.rotation_quaternion = (rest.inverted() @ tilt @ rest).to_quaternion()
        for bone in ("Clavicle.R", "Clavicle.L"):
            clav = a.rig.pose.bones[bone]
            fix = clav.bone.matrix_local.to_3x3()
            pitch = 0.0
            if place == "cast" and bone.endswith(".R"):
                pitch = {
                    "Bob": 0.426,
                    "Pony": 0.451,
                    "Host": 0.213,
                    "Lead": 0.228,
                    "Junior": 0.241,
                    "Senior": 0.193,
                }[mom]
            if place == "laugh" and bone.endswith(".R"):
                pitch = 0.334 if mom == "Pony" else 0.223
            pose = Matrix.Rotation(pitch, 3, "Y") @ Matrix.Rotation(-0.326 * pitch, 3, "Z")
            clav.rotation_quaternion = (fix.inverted() @ pose @ fix).to_quaternion()
        local = pb.bone.matrix_local.to_3x3()
        pb.rotation_quaternion = (local.inverted() @ tilt.inverted() @ swing @ local).to_quaternion()
        if place == "laugh":
            z -= 7.21 * c.zoom
        # At three quarters the shoulder advances as the chest turns.
        # Let the upper arm relax from the lifted clavicle.
        if place in ("cast", "laugh") and not a.male:
            upper = a.rig.pose.bones["Arm.R"]
            fix = upper.bone.matrix_local.to_3x3()
            motion = Matrix.Rotation(-0.327 if place == "cast" else -0.286, 3, "Y") @ Matrix.Rotation(
                0.168, 3, "X"
            )
            upper.rotation_quaternion = (fix.inverted() @ motion @ fix).to_quaternion()
        elif not a.male:
            a.rig.pose.bones["Arm.R"].rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        for label, v in expressions(expr).items():
            a.ctrl[label] = float(v)
        if place == "cast":
            a.ctrl["look_x"] = dict(
                Bob=-0.406, Pony=-0.493, Junior=-0.244, Host=-0.21, Lead=-0.101, Senior=0
            )[mom]
            a.ctrl["look_up"] = 0.044 if mom in ("Pony", "Bob") else -0.139 if mom == "Lead" else -0.163
            a.ctrl["asym"] = -0.223 if mom in ("Bob", "Lead") else -0.075
            if mom == "Host":
                a.ctrl["jaw"] = 0.941
                a.ctrl["brows"] = 0.118
                a.ctrl["wide"] = 0.405
                a.ctrl["look_x"] = -0.154
                a.ctrl["look_up"] = 0.076
                a.ctrl["smile"] = 0.862
                a.ctrl["cheek"] = 0.991
            if mom == "Pony":
                a.ctrl["cheek"] = 0.996
                a.ctrl["look_up"] = 0.174
                a.ctrl["look_x"] = -0.316
                a.ctrl["smile"] = 0.951
                a.ctrl["wide"] = 0.437
                a.ctrl["jaw"] = 0.873
                a.ctrl["asym"] = 0.277
            if mom == "Junior":
                a.ctrl["cheek"] = 0.773
                a.ctrl["look_x"] = 0.038
                a.ctrl["look_up"] = 0.034
                a.ctrl["smile"] = 0.828
            if mom == "Lead":
                a.ctrl["cheek"] = 0.381
                a.ctrl["smile"] = 0.654
            if mom == "Bob":
                a.ctrl["cheek"] = 0.816
                a.ctrl["smile"] = 0.696
                a.ctrl["look_up"] = 0.055
        a.ctrl.update_tag()
    for k, ob in a.surfaces.items():
        if k.endswith(".R") and (k.startswith("Arm") or k.startswith("Nail")):
            ob.hide_render = place in ("hand", "palm")
    a.rig.rotation_euler.z = -view * pi / 180
    s.frame_set(s.frame_current + 1)
    target = a.rig.matrix_world @ Vector(a.xyz((x, d, z)))
    if place in ("cast", "laugh"):
        # Frame from the moved neck hinge so torso changes don't clip hair.
        target += a.rig.matrix_world.to_3x3() @ (pb.head - pb.bone.head_local)
    point(s, *target, az=0, elev=elev, scale=max(w, h) * c.unit)
    return int(round(w * scale)), int(round(h * scale))


def draw(work, who, mult, samples, options):
    img = "png" if "alpha" in options else "jpg"
    s = clear()
    cam = configure(s, samples, transparent=img == "png")
    base = ["skin", "clothes", "face", "groom"]
    if "skip" in options:
        base.remove("clothes")
    if "body" in options:
        base = base[:2] if "clothes" in base else ["skin"]
    if "nogroom" in options:
        base.remove("groom")
    a = Actor(who, detail=0 if "low" in options else 1).setup(base)
    if "simple" in options:
        s.render.use_simplify = True
        s.render.simplify_subdivision = 0
        s.render.simplify_subdivision_render = 0
    if "portrait" in options:
        key(s, a.xyz(a.block.head), a.scale * a.block.zoom * 1000.0)
    else:
        runway(s, a)
    work.mkdir(parents=True, exist_ok=True)
    for where in options:
        if where in ("skip", "body", "nogroom", "low", "alpha", "portrait", "file", "simple"):
            continue
        w, h = frames(s, a, where, mult, samples)
        dest = work / (who + "-" + where.replace(":", "-") + "." + img)
        shoot(s, dest, w, h, denoise=samples >= 4)
        print("EXPOSED", dest, flush=True)
    if "file" in options:
        s.render.filepath = "//" + who + ".png"
        bpy.ops.wm.save_as_mainfile(filepath=str(work / (who + ".blend")), compress=True)


if __name__ == "__main__":
    work, who, scale, samples, *args = sys.argv[sys.argv.index("--") + 1 :]
    draw(Path(work).resolve(), who, float(scale), int(samples), args)
