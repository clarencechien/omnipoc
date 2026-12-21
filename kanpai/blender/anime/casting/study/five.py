"""Out at the noren. One performance, two cameras, 125 true 3D exposures."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from actor import Actor
from duet import PLAYERS, N, FPS, Portrait, performance, curve
from joints import point, mul, rigid, xr, yr, zr, unit, length, triangle, aim as swing, around, angle
from performer import bake, check
from shapes import geom, material, grid, ball, vec, tube
from studio import clear, configure, aim, lamp, shoot
from wisp import Hair, followers

COUNT = 5 * FPS
WIDE = 40
DECK_Z = -0.00024


def report(**details):
    print("STUDY", json.dumps(details), flush=True)


def blocking(actor):
    """Anchor the feet independently and lift the wrists on different beats."""
    # The standing take raises the left forearm nearly to the shoulder.
    # Reuse the contact projection from the main cloth pass before thickness.
    if actor.who == "Pony" and "Bunched sleeve.L" in actor.surfaces:
        from contact import clear_surface

        clear_surface(actor.surfaces["Bunched sleeve.L"], actor.surfaces["Arm.L"], 0.0056, 0.041)
    take = Portrait(actor)
    lead = actor.who == "Bob"
    sign = 1 if lead else -1
    t = np.arange(1, N + 1)
    d = np.deg2rad
    beat = curve(
        [
            (1, 0),
            (15, 0.21),
            (33, 0.88),
            (43, 1),
            (64, 0.43),
            (78, 0.89),
            (94, 0.5),
            (110, 0.06),
            (116, 0),
        ],
        t if lead else t + 7,
    )
    wave = np.sin((t - (13 if lead else 1)) * 0.135)
    _, rot = performance(actor.who)
    rot["Lumbar"] = yr(d(sign * (1.76 * beat - 0.94))) @ xr(d(-0.91 * beat))
    for key, body in list(rot.items()):
        rot[key] = yr(d(sign * (2.3 * beat - 0.69))) @ body
    pelvis = rot["Pelvis"] = yr(d(sign * (1.49 - 2.98 * beat))) @ zr(d(2.25 * sign * beat))
    shift = vec(sign * (0.037 * beat - 0.017), -0.008 * beat, -0.0148 - 0.0021 * wave + 0.0024 * beat)

    def put(key, orientation, offset=0):
        par = take.parents[key]
        start = take.rest[key][0]
        base = take.D[par] if par else take.world
        take.R[key] = orientation
        take.D[key] = rigid(orientation, point(base, start) - mul(orientation, start) + offset)

    def bone(k):
        return take.rest[k][1] - take.rest[k][0]

    def joint(k):
        return point(take.D[take.parents[k]], take.rest[k][0])

    put("Pelvis", pelvis, shift)
    for key in ("Lumbar", "Chest", "Neck", "Skull"):
        put(key, rot[key])
    for side, tag in ((1, ".L"), (-1, ".R")):
        inside = side == sign
        a, b, c = ("Thigh" + tag, "Shin" + tag, "Foot" + tag)
        root = joint(a)
        foot = take.rest[c][0] + [
            side * (0.019 if lead else 0.009),
            -side * sign * (0.023 if lead else -0.041),
            0.0,
        ]
        knee, ankle = triangle(root, foot, length(bone(a)), length(bone(b)), [side * 0.129, -1.0, 0.0])
        put(a, swing(bone(a), knee - root))
        put(b, swing(bone(b), ankle - knee))
        put(c, zr(np.full(N, d(side * (3.75 if inside else 6.3)))))
        if np.max(length(take.at(c) - foot)) > 0.001:
            raise ValueError("Foot slipping")

        clav = "Clavicle" + tag
        put(clav, rot[clav])
        arm, fore, twist, hand = (name + tag for name in ("Arm", "Forearm", "Twist", "Wrist"))
        root = joint(arm)
        # Pony lifts her left hand to her collarbone while Bob opens
        # her palm at waist level, then drops it as the laugh subsides.
        if not lead and not inside:
            gain = curve(
                [
                    (1, 0.11),
                    (10, 0.16),
                    (23, 0.64),
                    (35, 0.952),
                    (48, 1),
                    (61, 0.916),
                    (69, 0.984),
                    (83, 0.897),
                    (91, 0.92),
                    (111, 0.13),
                    (116, 0.086),
                ],
                t,
            )
            dest = [0.086, -0.174, -0.047]
            turn = 0.57
        elif lead and inside:
            gain = curve(
                [
                    (1, 0.24),
                    (15, 0.116),
                    (24, 0.31),
                    (39, 0.825),
                    (49, 0.52),
                    (65, 0.91),
                    (82, 0.749),
                    (97, 0.43),
                    (116, 0.18),
                ],
                t,
            )
            dest = [0.155, -0.294, -0.139]
            turn = -0.42
        else:
            gain = 0.061 + 0.083 * beat + 0.034 * wave
            dest = [side * 0.137, -0.258, -0.264]
            turn = 0.124
        idle = vec(
            side * (0.206 if lead else 0.188) + side * 0.004 * wave,
            -0.052 + 0.009 * wave,
            -0.391 + 0.005 * beat,
        )
        target = root - [side * 0.125, 0, 0] + idle + (dest - idle) * gain[:, None]
        target[:, 1] -= 0.112 * np.sin(gain * np.pi)
        # Let the fingertips sweep around the flared skirt as the torso
        # sways back. Apply the offset to the IK target before solving.
        if lead and not inside:
            away = 1.0 - 0.62 * beat
            target[:, 0] -= 0.024 * away
            target[:, 1] -= 0.011 * away
            target[:, 2] += 0.0082 * away
        elif not lead:
            # Ease both palms off the trouser legs. Give the sleeve room
            # to fold as Pony raises her left arm towards the collarbone.
            away = (1 - gain) ** 2 if not inside else 1 - 0.31 * beat
            target[:, 0] += side * 0.032 * away
            target[:, 1] -= 0.018 * away
            target[:, 2] += 0.011 * away
            if not inside:
                target[:, 1] -= 0.010 * gain**2
        pole = vec(side * (0.397 + 0.146 * gain), 0.675 - 0.497 * gain, -0.861)
        elbow, wrist = triangle(
            root, target, length(bone(arm)), length(bone(fore)) + length(bone(twist)), pole, flex=0.31
        )
        first, last = elbow - root, wrist - elbow
        shoulder = swing(bone(arm), first)
        shoulder = around(first, -side * 0.214 * gain) @ shoulder
        axis = unit(last)
        forearm = swing(mul(shoulder, bone(fore)), last) @ shoulder
        roll = side * (turn * gain + 0.08 * wave)
        put(arm, shoulder)
        put(fore, around(axis, roll * 0.31) @ forearm)
        put(twist, around(axis, roll * 0.89) @ forearm)
        palm = around(axis, roll) @ forearm
        desired = unit(axis + vec(-side * (0.106 + 0.115 * gain), 0.044 * gain, -0.293 + 0.516 * gain))
        palm = swing(mul(palm, bone(hand)), desired) @ palm
        put(hand, palm)
        for j in range(1, 6):
            r = palm
            for n, factor in enumerate((0.57, 0.93, 0.55), 1):
                bend = 1.07 if j == 1 else 2.4 + j * 0.69 + 3.5 * beat + 1.91 * wave - 2.8 * gain
                r = r @ yr(d(side * factor * bend))
                put(f"Finger.{j}.{n}" + tag, r)
        elbow_deg = np.rad2deg(angle(first, last))
        report(
            actor=actor.who,
            side=tag,
            elbow_deg=[round(float(x), 2) for x in (elbow_deg.min(), elbow_deg.max())],
            wrist_deg=round(float(np.rad2deg(angle(last, desired)).max()), 2),
            slip_mm=round(float(np.max(length(ankle - foot))) * 1000, 5),
        )
    take.world = np.broadcast_to(
        rigid(zr(d(sign * 9.1)), [-sign * 0.274, 0.008 * sign, 0]), take.world.shape
    ).copy()
    return take


def plank(name, mat, pos, size, radius=0.003):
    corners = np.array([[x, y, z] for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)])
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)]
    ob = geom(name, corners * np.array(size) * 0.5, faces, mat, recalc=False)
    ob.location = pos
    ob.data.polygons.foreach_set("use_smooth", np.zeros(6, bool))
    if radius:
        bevel = ob.modifiers.new("Rounded arris", "BEVEL")
        bevel.width = radius
        bevel.segments = 3
        bevel.harden_normals = True
    return ob


def section(name, mat, center, height, radius, sides=32):
    phi = np.linspace(0, np.pi * 2, sides, endpoint=False)[None]
    r = np.array(radius)[:, None]
    ring = vec(r * np.cos(phi), r * np.sin(phi), np.array(height)[:, None]) + center
    return geom(name, ring, grid(len(radius), sides, caps=True), mat)


def exterior():
    """Backlit lattice, paper lanterns and the bottles on the rear bar."""
    cedar = material("Smoked cedar", "552921", 0.36, 0.3, bump=(23, 0.2, 0.00076))
    walnut = material("Polished edge", "873d27", 0.31, 0.35, coat=0.13)
    tar = material("Iron", "221825", 0.44, metal=0.6)
    sky = material("Across the alley", "21425b", emit=1.17)
    window = material("Washi", "ffbb70", emit=2.35)
    coral = material("Silk", "ff4321", emit=3.18)
    gold = material("Silk", "ffb855", emit=8.61)
    light = material("Globe", "ffbd65", emit=34)
    shade = material("Indigo", "18243d", 0.69, sheen=0.27)
    boards = [
        material("Deck", c, 0.384, 0.31, bump=(32, 0.37, 0.00048), coat=0.11)
        for c in ("723824", "6e3524", "79402b", "633221")
    ]
    for j in range(26):
        plank("Sill", boards[j % 4], (0, -2.58 + j * 0.187, DECK_Z - 0.032), (6.7, 0.185, 0.064))
    plank("Dusk", sky, (0, 4.4, 1.56), (12, 0.18, 5), 0)
    plank("Beam", cedar, (0, 1.19, 2.15), (7, 0.25, 0.215))
    plank("Counter", cedar, (0, 2.07, 0.46), (4.3, 0.62, 0.9))
    plank("Lacquer", walnut, (0, 2.04, 0.933), (4.3, 0.715, 0.077), 0.018)
    for side in (-1, 1):
        x = 1.91 * side
        plank("Screen", window, (x, 1.295, 1.12), (1.81, 0.041, 2.35))
        plank("Frame", cedar, (x, 1.203, 0.27), (1.81, 0.111, 0.55))
        for i in range(11):
            plank("Kumiko", cedar, (x + (i - 5) * 0.178, 1.249, 1.22), (0.021, 0.04, 2.41))
        for i in range(8):
            plank("Leaded rail", walnut, (x, 1.221, 0.596 + i * 0.225), (1.84, 0.049, 0.023))
        for post in (1.023, 1.923, 2.816):
            plank("Door jamb", cedar, (post * side, 1.182, 1.21), (0.132, 0.164, 2.47), 0.009)
        for i in range(5):
            plank("Sliding door", cedar, (side * (0.91 - i * 0.06), 1.278, 1.05), (0.018, 0.06, 2.08))
    # Undulate each split flap independently and set a contrasting hem.
    for j in range(5):
        u = np.linspace(-0.19, 0.19, 53)[None]
        height = np.array([0, 0.018, 0.024, 0.16, 0.38, 0.421])[:, None]
        f = vec(
            u + (j - 2) * 0.384,
            1.047 + 0.03 * np.sin(u * 23 + j) + np.cos(u * 49 + j) * (0.021 - 0.036 * height),
            1.856 + height + 0.017 * np.sin(u * 13 + j),
        )
        geom("Noren", f, grid(6, 53, False), shade)
        geom("Selvedge", f[1:3] - (0, 0.0014, 0), grid(2, 53, False), window)
    # Distant globes hang from two sagging wires behind the counter.
    for j in range(2):
        u = np.linspace(-2.9, 2.9, 64)
        z = 1.289 + j * 0.471 + 0.122 * np.cos(2.24 * u + 2.71 * j)
        line = vec(u, 3.23 + j * 0.645, z)
        geom("Wire", tube(line, 0.0051), grid(len(line), 10), tar)
        for k, pos in enumerate(line[::3]):
            c = pos - (0, 0, 0.054)
            section("Socket", tar, pos, [-0.029, 0], [0.019, 0.012], 12)
            geom(
                "Filament",
                ball(c, 0.026 + 0.012 * (k % 3), 10, 16),
                grid(10, 16, caps=True),
                gold if (k + j) % 4 == 3 else light,
            )

    # Each real rib catches its own edge light.
    def lantern(x, y, z, scale, paper):
        center = [x, y, z]
        t = np.linspace(-1, 1, 127)
        bulb = 0.151 * np.sqrt(1 - 0.763 * t**4) * (1.0 + 0.021 * np.cos(20 * np.pi * t))
        section("Chochin", paper, center, 0.226 * scale * t, scale * bulb, 48)
        for sign in (1, -1):
            h = np.array([0.211, 0.224, 0.24, 0.251])
            section("Cap", tar, center, sign * scale * h, scale * np.array([0.091, 0.088, 0.09, 0.08]))
        section("Suspension", tar, center, [0.241 * scale, 1], [0.0054, 0.0054], 12)
        for i in range(2, 20, 2):
            q = i * 0.1 - 1
            r = 0.151 * np.sqrt(1 - 0.763 * q**4) * 1.022 * scale
            section("Reed", walnut, center, [q * 0.226 * scale - 0.00255, q * 0.226 * scale], [r, r])

    for side in (1, -1):
        lantern(side * 1.232, 0.836, 1.413 + side * 0.079, 1.11, coral)
        lantern(side * 0.773, 1.741, 1.48 + side * 0.093, 0.669, gold)
        lantern(side * 1.67, 0.906, 1.706 - side * 0.079, 0.82, gold)
    glass = [material("Bottle", c, 0.16, 0.51, coat=0.5) for c in ("243c37", "392230", "233449")]
    for j, x in enumerate((-0.83, -0.718, -0.617, 0.032, 0.147, 0.524, 0.627, 0.794)):
        v = np.array([0, 0.012, 0.148, 0.173, 0.191, 0.207, 0.264, 0.268, 0.286]) * (
            0.76 + 0.117 * (j % 4)
        )
        c = [x, 1.954, 0.973]
        section(
            "Sake", glass[j % 3], c, v, [0.034, 0.045, 0.045, 0.038, 0.022, 0.014, 0.013, 0.015, 0.015]
        )
        section("Label", boards[j % 4] if j % 2 else window, c, [0.037, 0.113], [0.0454, 0.0454])


def lighting(scene):
    def soft(name, pos, w, size, tint, z=1.303):
        lamp(scene, name, pos, (0, 0, z), w, size, tint)

    soft("Apricot", (0.71, -1.528, 2.362), 188, (1.204, 1.17), (1.0, 0.779, 0.523))
    soft("Shop window", (-0.814, -1.81, 1.139), 55.71, (1.19, 1.29), (1.0, 0.771, 0.605))
    soft("Amber outline", (-0.744, 0.554, 1.786), 248, (0.194, 1.41), (1.0, 0.443, 0.109))
    soft("Honey", (0.72, 0.705, 1.776), 214, (0.188, 1.486), (1.0, 0.509, 0.204))
    soft("Sky", (0.1, 0.28, 2.821), 25, 0.78, (0.57, 0.696, 1.0))
    soft("Satin", (-1.3, -0.172, 1.647), 47, (0.13, 1.64), (1.0, 0.702, 0.41))
    soft("Footlights", (0, -0.697, 0.131), 8.873, (1.58, 0.51), (1.0, 0.627, 0.468), 0.62)


def camera(cam, frame):
    lens = cam.data
    lens.type = "PERSP"
    lens.dof.use_dof = True
    lens.dof.aperture_blades = 8
    if frame <= WIDE:
        u = (frame - 1) / (WIDE - 1)
        lens.lens = 49
        target = (0.007 + 0.011 * u, -0.03, 0.833)
        cam.location = (-0.392 + 0.499 * u, -4.962 + 0.435 * u, 1.107 + 0.172 * u)
        lens.dof.aperture_fstop = 1.83
    else:
        u = (frame - WIDE - 1) / (COUNT - WIDE - 1)
        v = u * u * (3 - 2 * u)
        lens.lens = 71
        target = (0.006 + 0.022 * np.sin(2 * np.pi * u), -0.108, 1.383 + 0.024 * v)
        cam.location = (0.109 - 0.225 * u, -2.716 + 0.409 * v, 1.519 - 0.075 * u)
        lens.dof.aperture_fstop = 2.54
    aim(cam, target)
    lens.dof.focus_distance = (cam.location - Vector(target)).length


def device(scene):
    pref = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            pref.compute_device_type = backend
            pref.refresh_devices()
        except TypeError:
            continue
        found = []
        for dev in pref.devices:
            dev.use = dev.type == backend
            if dev.use:
                found.append(dev.name)
        if len(found) == 1:
            scene.cycles.device = "GPU"
            scene.cycles.use_denoising = True
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
            scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
            if hasattr(scene.cycles, "denoising_use_gpu"):
                scene.cycles.denoising_use_gpu = True
            report(device=found[0], backend=backend, version=bpy.app.version_string)
            return
    raise RuntimeError("No OptiX or CUDA GPU. Exiting without a CPU fallback.")


def tick(frame):
    return 1 + (N - 1) * ((frame - 1) / (COUNT - 1))


def run(args):
    start = time.monotonic()
    scene = clear()
    cam = configure(scene, args.samples, world=(0.147, 0.153, 0.22))
    scene.render.image_settings.compression = 16
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_min_samples = min(10, args.samples)
    scene.cycles.adaptive_threshold = 0.039
    if args.gpu:
        device(scene)
    hair = []
    for who in PLAYERS:
        actor = Actor(who, shot="five").setup()
        bake(actor, blocking(actor))
        check(scene, actor, [1, 19, 34, 49, 76, 101, N])
        if args.guides:
            from scene import unpack

            followers(unpack(args.guides / (who + ".npz"), actor))
        else:
            hair.append(Hair(actor, args.work))
        report(built=who, elapsed=round(time.monotonic() - start, 2))
    exterior()
    lighting(scene)
    args.out.mkdir(parents=True, exist_ok=True)
    frames = args.frames or list(range(1, COUNT + 1))
    if not all(1 <= f <= COUNT for f in frames):
        raise ValueError("Frame outside shot")
    report(ready=True, elapsed=round(time.monotonic() - start, 2), samples=args.samples)
    with ThreadPoolExecutor(max_workers=len(PLAYERS)) as pool:
        future = []
        for j, f in enumerate(frames):
            began = time.monotonic()
            pos = tick(f)
            scene.frame_set(int(pos), subframe=pos - int(pos))
            contacts = [h.pose(pos, next_pose.result()) for h, next_pose in zip(hair, future)]
            if not future:
                contacts = [h.pose(pos) for h in hair]
            if j + 1 < len(frames):
                next_tick = tick(frames[j + 1])
                future = [pool.submit(h.prepare, next_tick) for h in hair]
            camera(cam, f)
            path = args.out / (f"{f:03d}" + (".png" if args.gpu else ".jpg"))
            shoot(
                scene,
                path,
                args.width,
                args.width * 9 // 16,
                denoise=not args.gpu and args.samples >= 4,
            )
            if not path.exists() or path.stat().st_size < 2048:
                raise RuntimeError(f"Empty frame {f}")
            report(
                frame=f,
                seconds=round(time.monotonic() - began, 3),
                elapsed=round(time.monotonic() - start, 2),
                pairs=sum(c["audit_pairs"] for c in contacts),
                residual=sum(c["after"] for c in contacts),
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--samples", type=int, default=40)
    parser.add_argument("--frames", type=int, nargs="+")
    parser.add_argument("--guides", type=Path, help="Local composition proofs only")
    parser.add_argument("--gpu", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.gpu and args.guides:
        parser.error("Use live guide and per-fibre contact for final renders")
    run(args)
