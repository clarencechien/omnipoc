"""Anatomical limb sections, sleeve ease and cuff motion on the shot rig."""

from math import pi
import numpy as np
from frame import gauss, hide, pbd, sigmoid, surf
from palms import transform, unit
from stagecraft import name
from cloth720 import skin_pose, write
from bind import bind_skin


def profile(samples, at):
    return np.interp(at, *zip(*samples))


def fit(s, r, pose, stats, trunk, skinmat, cloth, white, skin):
    who = r.name[4:]
    if s.get("sewn"):
        import fabric
    under = {o["under"]: o for o in s.objects if "under" in o}
    build = {"Bob": 0.894, "Pony": 0.913, "Host": 1.07, "Senior": 1.07, "Lead": 0.997, "Junior": 0.984}[
        who
    ]
    for side in (".R", ".L"):
        wrist = s.objects[who + ".Cuff" + side]
        for o in wrist.children_recursive:
            if o.type == "MESH":
                hide(o)
    for obj in list(r.children):
        tag = name(obj)
        if tag not in ("Trouser", "Wool"):
            continue
        leg = tag == "Trouser"
        side = obj.vertex_groups[1].name[-2:]
        grip = not leg and "Digit.5.1" + side in pose
        a, b, c = [
            pose[k + side][:, :3, 3]
            for k in (["Thigh", "Shin", "Foot"] if leg else ["Sleeve", "Cuff", "Hand"])
        ]
        up = unit(b - a)
        fore = unit(c - b)
        bend = (1 - np.sum(up * fore, -1).clip(-1, 1))[:, None, None]
        source = skin_pose(obj, skin)
        x = source.mean(2)
        radial = unit(source - x[:, :, None])
        # Shorten the forearm cloth to the anatomical wrist, distinct from
        # the original animation target at the centre of the pint handle.
        u = np.arange(30)[None, :, None]
        rotate = sigmoid((u - 15) / 14)
        if not leg:
            wrist_axis = pose[("Hand" if grip else "Palm") + side][:, :3, 0]
            if grip:
                back = unit(-fore * 0.78 + wrist_axis * (-0.22 if side == ".R" else 0.22))
                end = c + back * 0.082
            else:
                end = c - fore * 0.027
            q = sigmoid((u - 15) / 14)
            x += q * (end - x[:, -1])[:, None, :]
            # Forearm twist distributes roll up to the elbow.
            flex = pose["Palm" + side][:, :3, 0]
            n = unit(np.cross(fore, flex))
            m = unit(np.cross(n, fore))
            theta = np.unwrap(np.arctan2((radial[:, -1, 0] * n).sum(1), (radial[:, -1, 0] * m).sum(1)))
            twist = np.clip(theta[0] - theta, -0.82, 0.82)[:, None, None] * rotate * 0.68
            spin = unit(np.gradient(x, axis=1))[:, :, None]
            radial = unit(radial + np.cross(spin, radial) * twist[..., None])
            if s.get("silhouette_fit"):
                import proportions

                proportions.elbow_curve(x, radial, a, b, end)
        joint = unit(up - fore)
        outside = np.sum(radial * joint[:, None, None], -1)
        inside = np.maximum(-outside, 0)
        phi = np.arange(18)[None, None, :] * pi / 9
        if leg:
            rad = profile(
                [
                    (0, 0.043),
                    (2, 0.072),
                    (4, 0.086),
                    (7, 0.082),
                    (11, 0.067),
                    (14, 0.058),
                    (16, 0.062),
                    (19, 0.056),
                    (22, 0.059),
                    (25, 0.046),
                    (29, 0.033),
                ],
                u,
            )
            back = np.sum(radial * pose["Shin" + side][:, None, None, :3, 2], axis=-1)
            radius = build * (
                rad + 0.009 * back * gauss(u - 22, 3) + 0.006 * outside * gauss(u - 13, 2.3)
            )
            drape = profile(
                [(0, 0.01), (4, 0.009), (9, 0.013), (14, 0.014), (21, 0.017), (26, 0.023), (29, 0.026)],
                u,
            )
            if who == "Bob" and s.name == "28d":
                drape *= 0.16
            loose = 0.7
        else:
            # Narrow wrist, flexor mass, biceps and raised deltoid.
            rad = profile(
                [
                    (0, 0.057),
                    (3, 0.066),
                    (5, 0.064),
                    (8, 0.057),
                    (11, 0.048),
                    (14, 0.044),
                    (16, 0.046),
                    (19, 0.05),
                    (22, 0.045),
                    (25, 0.037),
                    (28, 0.031),
                    (29, 0.029),
                ],
                u,
            )
            flexor = 0.008 * bend * inside * gauss(u - 8, 2.9)
            radius = build * (
                rad
                + flexor
                + 0.006 * outside * gauss(u - 14, 2.2)
                + 0.0045 * np.cos(2 * phi + rotate) * gauss(u - 20, 4)
            )
            drape = profile(
                [
                    (0, 0.01),
                    (3, 0.017),
                    (6, 0.015),
                    (10, 0.012),
                    (14, 0.011),
                    (18, 0.011),
                    (22, 0.009),
                    (26, 0.011),
                    (29, 0.011),
                ],
                u,
            )
            if who == "Bob":
                drape = drape + 0.016 * gauss(u - 20, 5)
            if who == "Pony":
                drape = drape + 0.007 * gauss(u - 22, 4)
            if who == "Host":
                drape = drape + 0.011 * gauss(u - 19, 5)
            loose = 0.46
        if s.get("silhouette_fit"):
            import proportions

            if leg and s.name in ("28d", "30b"):
                radius = proportions.trouser_radius(who, u) * 0.819
                drape = radius * 0.20
            elif not leg:
                radius *= proportions.sleeve_scale(who, u)
                drape = drape * 0.82
        if s.get("human_capture"):
            import wardrobe

            if not leg:
                radius *= wardrobe.CUT[who][-2]
        core = x[:, :, None] + radial * radius[..., None]
        # Soft contact lining and outer drape solve in two steps. Pull the
        # inner elbow in and stretch the opposite seam as the limb bends.
        comp = inside * bend * gauss(u - 14, 4)
        amplitude = 0.0016 + 0.007 * comp + 0.004 * gauss(u - 16, 4) + 0.0035 * gauss(u - 25, 2.35)
        if leg:
            amplitude += 0.005 * gauss(u - 26, 3)
        phase = (
            1.32 * u
            + 1.22 * np.cos(phi + u * 0.12)
            + 0.9 * np.sin(2 * phi - 0.22 * u)
            + 0.5 * bend
            + 1.1 * outside
        )
        folded = amplitude * (0.74 * np.sin(phase) + 0.3 * np.sin(phase * 1.71 + 2 * phi))
        crease = 0.0022 * np.cos(3 * phi + 0.21 * u) + 0.0012 * np.sin(6 * phi - u * 0.09)
        delta = drape + folded + crease - 0.012 * comp
        if s.get("human_capture") and not leg:
            wardrobe.elbow(who, u, phi, inside, bend, delta)
        if leg and who == "Bob" and s.name == "28d":
            delta *= 0.29
        lining = pbd(core + radial * (drape * 0.36)[..., None], core, radial, loose, 0.00073)
        coat = pbd(core + radial * delta[..., None], lining, radial, loose, 0.0013)
        if not leg and (s.get("silhouette_fit") or s.name in ("11", "19")):
            # The inside of tightly flexed elbows can exceed the travel
            # budget of the cloth solve. Enforce clearance after clamping,
            # before the rolled cuffs are resampled.
            gap = ((coat - lining) * radial).sum(-1)
            coat += radial * np.maximum(0.0022 - gap, 0)[..., None]
        if leg:
            # The upper trouser blocks retain the shared fly and crotch.
            k = sigmoid((u - 5) / 5)[..., None]
            if s.get("silhouette_fit") and s.name in ("28d", "30b"):
                proportions.trousers(who, coat, lining, radial, x, source, u, bend)
                if s.get("human_capture") and who in ("Lead", "Junior", "Senior", "Host"):
                    wardrobe.crease(who, u, coat, lining, radial)
            else:
                coat = source * (1 - k) + coat * k
            if s.get("sewn"):
                fabric.leg(
                    s, who, side, core, radial, lining, coat, stats, u, obj, skinmat, pose, trunk
                )
        else:
            # Reuse every vertex of the cut armhole. Shape an inset sleeve
            # cap by blending the deltoid arc out to the biceps stations.
            edge = trunk.reshape(len(trunk), -1, 3)[:, obj["seam_indices"][:]]
            edge = transform(pose["root"], edge)
            t = (np.arange(8) / 8)[None, :, None, None]
            start = coat[:, 8:9]
            cap = unit(edge - edge.mean(1, keepdims=True))
            upaxis = pose["root"][:, :3, 2]
            outward = unit(cap + radial[:, 8] * 0.73 + upaxis[:, None] * 0.38)
            lift = (np.sum(upaxis * up, axis=1) + 1) * 0.5
            fullness = 0.016 + 0.007 * np.sum(cap * upaxis[:, None], -1) + 0.006 * lift[:, None]
            if s.get("silhouette_fit"):
                fullness = fullness * 0.63
            coat[:, :8] = (
                edge[:, None] * (1 - t)
                + start * t
                + np.sin(pi * t) * fullness[:, None, :, None] * outward[:, None]
            )
            if s.get("human_capture"):
                # Smooth transition to the biceps with the cut armhole fixed.
                smooth = coat[:, 7:9].copy()
                for _ in range(3):
                    coat[:, 1:10] = 0.20 * coat[:, :9] + 0.60 * coat[:, 1:10] + 0.20 * coat[:, 2:11]
                coat[:, 7:9] = 0.73 * coat[:, 7:9] + 0.27 * smooth
            if s.get("sewn"):
                fabric.sleeve(s, who, coat, radial, u, phi, bend)
                fabric.drape(s, who, "arm" + side, core, radial, lining, coat, stats)
            # Set a genuine fabric cuff with rolled ends. The old cuff is
            # hidden, including its circular face cap over the wrist.
            if who in ("Host", "Bob"):
                # Expose the lower arm under a turned sleeve. The end of
                # the outer sleeve and its lining travel up the same arc.
                k = 19 if who == "Host" else 24
                if s.get("sewn") and who == "Bob":
                    k = 21
                part = core[:, k - 2 :].copy()
                surf("Forearm " + who + side, r, part, skinmat)
                endring = coat[:, k]
                normal = unit(endring - endring.mean(1, keepdims=True))
                radius = (
                    np.array([0.067, 0.075, 0.076, 0.075, 0.073, 0.059])
                    if who == "Host"
                    else np.array([0.047, 0.052, 0.052, 0.052, 0.051, 0.039])
                )
                if s.get("sewn") and who == "Bob":
                    radius = np.array([0.055, 0.061, 0.059, 0.057, 0.055, 0.046])
                offsets = np.array([-0.05, -0.045, -0.031, -0.003, 0.002, 0.005])
                if s.get("sewn") and who == "Bob" and s.name == "28d":
                    offsets += 0.027
                facing = (
                    x[:, k, None, None]
                    + normal[:, None] * radius[None, :, None, None]
                    + fore[:, None, None] * offsets[None, :, None, None]
                )
                surf("Rolled sleeve " + who + side, r, facing, cloth, thick=0.0032)
                for layer in [coat, lining]:
                    source = layer[:, 8:].copy()
                    sample = np.linspace(0, k - 8, 22)
                    i = np.floor(sample).astype(int)
                    t = (sample - i)[None, :, None, None]
                    layer[:, 8:] = source[:, i] * (1 - t) + source[:, i + 1] * t
            else:
                axis = fore
                if s.get("silhouette_fit"):
                    axis = -back if grip else fore
                    proportions.end_sleeve(coat, lining, radial, x, axis, who)
                cuff(r, side, who, coat, cloth, white, axis)
                if s.get("human_capture") and who in ("Lead", "Junior", "Senior"):
                    wardrobe.buttons(r, side, coat, axis)
        if not leg and who in ("Host", "Bob") and s.name in ("11", "19"):
            radial = unit(lining - lining.mean(2, keepdims=True))
            gap = ((coat - lining) * radial).sum(-1)
            coat[:, 8:] += radial[:, 8:] * np.maximum(0.0022 - gap[:, 8:], 0)[..., None]
        body = surf(
            ("Limb / leg" if leg else "Limb / arm") + side + " " + who, r, core, skinmat, hidden=True
        )
        body["role"] = "deforming body collider"
        for dst, q in [(obj, coat), (under[obj.name], lining)]:
            write(dst, bind_skin(dst, q.reshape(len(q), -1, 3), skin))
        if not leg:
            obj.data.materials[0] = cloth
            for face in obj.data.polygons:
                face.material_index = 0
        stats[("leg" if leg else "arm") + side] = {
            "twist_deg": 0 if leg else round(float(np.max(abs(twist)) * 180 / pi), 2),
            "cuff_setback_mm": None if leg else round(float(np.linalg.norm(end[0] - c[0]) * 1000), 2),
            "min_outer_gap_mm": round(
                float(1000 * np.sum((coat[:, 10:] - lining[:, 10:]) * radial[:, 10:], -1).min()), 3
            ),
        }


def cuff(r, side, who, coat, cloth, white, axis):
    base = coat[:, -1]
    center = base.mean(1, keepdims=True)
    n = unit(base - center)
    n = unit(n - (n * axis[:, None]).sum(-1, keepdims=True) * axis[:, None])
    z = np.array([-0.018, -0.012, -0.003, 0.001, 0.013, 0.015, 0.016, 0.016])
    d = np.array([0.038, 0.039, 0.038, 0.038, 0.038, 0.038, 0.036, 0.032])
    band = cloth if who in ("Host", "Pony", "Bob") else white
    if who in ("Bob", "Pony"):
        d *= 0.915
    if r.get("silhouette_fit"):
        d *= 0.88
        z = np.array([-0.009, -0.005, 0.001, 0.004, 0.012, 0.014, 0.015, 0.015])
    pts = (
        center[:, None]
        + axis[:, None, None] * z[None, :, None, None]
        + n[:, None] * d[None, :, None, None]
    )
    surf("Wrist facing " + side, r, pts, band, thick=0.0018)
    q = coat[:, [27, 28, 29, 29, 29]]
    m = q.mean(2, keepdims=True)
    outline = m + (q - m) * np.array([0.99, 1.015, 1.04, 0.99, 0.88])[None, :, None, None]
    outline[:, 3:] += axis[:, None, None] * 0.003
    surf("Turnback " + side, r, outline, cloth, thick=0.0019)
