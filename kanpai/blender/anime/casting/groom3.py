"""Groom in drawing coordinates. Continuous undercoat, swept sections, offset fibres."""

from math import sin, cos, pi
import numpy as np
import bpy
from shapes import material, col, sample, mix, unit, vec, smooth, weight, gauss, grid, setv

DYE = {
    "Bob": ("241823", "41212b", "a56649"),
    "Pony": ("321615", "662b20", "dd9765"),
    "Lead": ("24171a", "49271e", "9f5131"),
    "Junior": ("301917", "54291a", "ad5b29"),
    "Senior": ("443538", "907d76", "e7d5c3"),
    "Host": ("160f13", "36201c", "7b4b35"),
}


def melanin(who):
    base, warm, tip = DYE[who]
    m = material(
        "Moire | " + who, warm, 0.397, 0.184, paint=True, sheen=0.009 if who == "Host" else 0.016
    )
    tree = m.node_tree
    bs = tree.nodes.get("Principled BSDF")
    # The comb runs along V. Stretch the main specular lobe across the
    # fibres. Warm light scattered from the far side is strongest near
    # the silhouettes of the thin bunches.
    girl = who in ("Bob", "Pony")
    setv(
        bs,
        Anisotropic=0.694 if girl else 0.581,
        Anisotropic_Rotation=0.013,
        Specular_Tint=(1.0, 0.857, 0.735, 1.0) if girl else (1.0, 0.911, 0.811, 1.0),
    )

    def node(kind, x, y):
        p = tree.nodes.new("ShaderNode" + kind)
        p.location = (x, y)
        return p

    link = tree.links.new
    coords = node("TexCoord", -1630, 0)
    dirs = node("VectorMath", -1390, -50)
    dirs.operation = "MULTIPLY"
    dirs.inputs[1].default_value = (64.6, 1.173, 0.0)
    link(coords.outputs["UV"], dirs.inputs[0])
    noise = node("TexNoise", -1150, -30)
    setv(noise, Scale=1.13, Detail=2.46, Roughness=0.48)
    link(dirs.outputs[0], noise.inputs["Vector"])
    mapping = node("MapRange", -914, -85)
    for i, v in enumerate([0.301, 0.684, 0.083, 2.611], 1):
        mapping.inputs[i].default_value = v
    link(noise.outputs["Fac"], mapping.inputs[0])
    tint = node("MixRGB", -320, 285)
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 0.958
    layer = next(p for p in tree.nodes if p.bl_idname == "ShaderNodeVertexColor")
    layer.location = (-675, 390)
    link(layer.outputs[0], tint.inputs[1])
    link(mapping.outputs["Result"], tint.inputs[2])
    link(tint.outputs[0], bs.inputs["Base Color"])
    # Preserve the local fibre colour in the shadow between layers.
    # Only a trace of warm interreflection reaches the deepest roots.
    link(tint.outputs[0], bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value = 0.174 if girl else 0.061
    if hasattr(m.cycles, "emission_sampling"):
        m.cycles.emission_sampling = "NONE"
    bump = node("Bump", -380, -220)
    setv(bump, Strength=0.402 if girl else 0.488, Distance=0.000147)
    link(noise.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs["Normal"], bs.inputs["Normal"])
    tangent = node("Tangent", -299, -498)
    tangent.direction_type = "UV_MAP"
    tangent.uv_map = "Comb"
    link(tangent.outputs[0], bs.inputs["Tangent"])
    back = node("BsdfTranslucent", 106, -422)
    back.inputs[0].default_value = (*col(tip), 1.0)
    link(bump.outputs[0], back.inputs["Normal"])
    value = node("LayerWeight", -466, -683)
    value.inputs["Blend"].default_value = 0.53
    fringe = node("MapRange", -207, -667)
    link(value.outputs["Facing"], fringe.inputs[0])
    for i, v in enumerate([0.224, 0.911, 0.012, 0.36 if girl else 0.189], 1):
        fringe.inputs[i].default_value = v
    mix = node("MixShader", 432, -27)
    link(fringe.outputs[0], mix.inputs[0])
    link(bs.outputs[0], mix.inputs[1])
    link(back.outputs[0], mix.inputs[2])
    output = tree.nodes.get("Material Output")
    output.location = (739, 0)
    link(mix.outputs[0], output.inputs[0])
    return m


def filament(color, who):
    # Multiple scattering in the thin contour fibres. The broad, dyed
    # surfaces below keep the intended contact shadows and graphic mass.
    mat = bpy.data.materials.new("Fine yarn | " + who)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.remove(tree.nodes.get("Principled BSDF"))
    shader = tree.nodes.new("ShaderNodeBsdfHairPrincipled")
    shader.model = "CHIANG"
    shader.parametrization = "COLOR"
    shader.location = (-183, 254)
    setv(
        shader,
        Color=(*color, 1.0),
        Roughness=0.365,
        Radial_Roughness=0.428,
        IOR=1.478,
        Random_Roughness=0.267,
    )
    info = tree.nodes.new("ShaderNodeHairInfo")
    info.location = (-438, -37)
    tree.links.new(info.outputs["Random"], shader.inputs["Random"])
    tree.links.new(shader.outputs[0], tree.nodes.get("Material Output").inputs[0])
    return mat


def hcurves(h, paths, radii, mat, parent=None, label="Combed fibres"):
    if not paths:
        return
    pool = bpy.data.hair_curves.new(label)
    pool.add_curves([len(p) for p in paths])
    flat = np.concatenate(paths)
    positions = h.xyz(flat).astype("f")
    pool.attributes["position"].data.foreach_set("vector", positions.ravel())
    radius = pool.attributes.new("radius", "FLOAT", "POINT")
    radius.data.foreach_set("value", (np.concatenate(radii) * h.scale).astype("f"))
    pool.materials.append(mat)
    ob = bpy.data.objects.new(label, pool)
    ob.parent = parent or h.parent
    bpy.context.scene.collection.objects.link(ob)
    return ob


def spline(values, n):
    """Centripetal cubic path through part, ridge, wave and curled tip."""
    v = np.asarray(values, float)
    w = np.maximum(0.01, np.linalg.norm(np.diff(v[:, :3], axis=0), axis=1) ** 0.75)
    d = np.diff(v, axis=0) / w[:, None]
    u = np.r_[0, np.cumsum(w)]
    a = (d[1:] * w[:-1, None] + d[:-1] * w[1:, None]) / (w[1:] + w[:-1])[:, None]
    d = np.vstack((d[0], a, d[-1]))
    f = np.linspace(0, u[-1], n)
    i = np.maximum(np.searchsorted(u, f) - 1, 0)
    ww = w[i, None]
    t = (f - u[i])[:, None] / ww
    s = v[i] + (v[i + 1] - v[i]) * smooth(t) + ww * t * (1 - t) * (d[i] * (1 - t) - d[i + 1] * t)
    if v.shape[1] > 3:
        s[:, 3:] = np.column_stack(list(sample(np.column_stack((u, v[:, 3:])), f)))
    return s


class Groom:
    def __init__(self, h, seed=960, tag="Coiffure", parent=None):
        self.h = h
        self.parent = parent or h.parent
        self.tag = tag
        self.rng = np.random.default_rng(seed)
        self.detail = h.detail
        self.count = 0
        self.base, self.warm, self.light = [col(x) for x in DYE[h.who]]
        self.color = melanin(h.who)
        self.dark = material(
            "Root shadow | " + h.who, (col("857065") if h.who == "Senior" else self.base), 0.458, 0.163
        )
        self.strands = [([], []) for _ in range(3)]
        self.lock_index = [[] for _ in range(3)]
        self.shells = []

    def cap(self, outline, extra=3.0, wid=1.0):
        h = self.h
        a = np.linspace(-pi, pi, 128, endpoint=False)[None]
        t = np.linspace(0, 1, 62)[:, None]
        theta = abs(a) * 180 / pi
        (stop,) = sample(outline, theta)
        edge = (0.82 * np.sin(13 * a + 2.2) + 0.56 * np.cos(a * 24) + 0.34 * np.sin(73 * a)) * (
            0.56 + abs(np.sin(a))
        )
        top = h.skull[0][0] + 1
        z = top + (stop - top + edge) * t
        w, _, _ = sample(h.skull, z)
        x = w * np.sin(a)
        d = h.calc(x, z, np.cos(a))
        radius = (extra + 2.96 * np.sin(pi * t) ** 1.5) * np.sin(t * pi / 2) ** 0.32
        radius = radius * (0.9 + 0.097 * np.cos(a * 19 + t))
        q = vec(x * wid + radius * np.sin(a), d + np.cos(a) * radius, z - extra * (1 - t) ** 1.33)
        q = np.concatenate((q, q[-1:] * [0.944, 0.909, 1.0] + [0, 0, 1.8]), axis=0)
        h.panel("Hairline", q, self.dark, caps=True, parent=self.parent)

    def lock(
        self, keys, depth=0.47, normal=(0, 1, 0), tone=0.48, spiral=0.0, fine=1.0, fuzz=1.0, steps=0
    ):
        """A section's roll is parallel-transported through the curl. No fixed
        global up-vector that can flip a large slice across the face."""
        largest = max(v[3] for v in keys)
        macro = largest > 10
        count = (45 if macro else 30) if self.detail >= 1 else (29 if macro else 21)
        n = steps or max(count, 4 * len(keys))
        cols = (32 if self.detail >= 1 else 20) if macro else 14
        q = spline(keys, n)
        if self.h.girl and self.tag not in ("High pony", "Tendril cheek", "Loose part", "Fringe ends"):
            # Taper the inner locks across the forehead before building
            # the transported frame. Keep the fine tips and individual
            # fibres attached to the moving section.
            x, d, z = q[:, :3].T
            front = smooth((d - 72) / 51) * smooth((107 - abs(x)) / 48)
            fringe = front * gauss(z + 64, 53)
            light = 0.54 if self.h.bob else 0.306
            q[:, 3:] *= (1 - light * fringe)[:, None]
            if self.h.bob:
                gap = np.tanh((x + 19) / 21) * gauss(x + 6.3, 53) * fringe
                q[:, 0] += gap * 8.61
                q[:, 2] -= fringe * (4.9 + 1.76 * sin(self.count * 3.27))
        if self.tag == "High pony":
            # Each part takes a slightly different S-curve after the tie.
            # The mass falls behind the neck, with a few tips curling back
            # into the light. Keep the knot pinned and differentiate the tips.
            x, d, z = q[:, :3].T
            wave = smooth((z + 66) / 121)
            tip = smooth((z - 78) / 136)
            loose = smooth((27 - largest) / 24)
            a = sin(self.count * 5.719)
            b = cos(self.count * 2.876)
            phase = (z - 48) / 37 + 0.86 * b + loose * 0.51 * a
            q[:, 0] += wave * (
                (8.88 + 6.77 * loose) * np.sin(phase) + (x + 82) * 0.034 - 8.85 + 9.72 * a
            )
            q[:, 1] += wave * (-9.43 + (10.7 + 5.4 * loose) * np.cos(phase - 0.71 * a) + 10.4 * b)
            q[:, 2] -= tip * (6.74 - 10.5 * a + 5.63 * b)
            q[:, 3:] *= (1 - 0.146 * wave - 0.062 * tip)[:, None]
        p = q[:, :3]
        tan = unit(np.gradient(p, axis=0))
        hint = np.array(normal, float)
        if hint.ndim == 1:
            hint = np.broadcast_to(hint, (n, 3))
        elif len(hint) != n:
            hint = spline(hint, n)
        # Track the desired surface normal along a transported frame.
        w = unit(np.cross(tan, hint))
        a = np.empty_like(w)
        i = n // 2
        a[i] = w[i]
        for sign in (-1, 1):
            for j in range(i + sign, -1 if sign == -1 else n, sign):
                ref = a[j - sign]
                pr = ref - (ref @ tan[j]) * tan[j]
                goal = w[j] if w[j] @ pr > 0 else -w[j]
                coef = 1 - abs(tan[j] @ unit(hint[j]))
                a[j] = unit(pr + (coef**2) * 2 * goal)
        b = np.cross(a, tan)
        v = np.linspace(0, 1, n)
        if b[i] @ hint[i] < 0:
            b = -b
        if spiral:
            phase = spiral * (v - 0.44)[:, None]
            a, b = a * np.cos(phase) + b * np.sin(phase), b * np.cos(phase) - a * np.sin(phase)
        factor = self.rng.random()
        radius = np.maximum(q[:, 3], 0.04)
        deep = radius * depth if q.shape[1] < 5 else np.maximum(q[:, 4], 0.04)
        a = a * radius[:, None]
        b = b * deep[:, None]

        def form(theta):
            g = theta + 0.121 * np.sin(4.4 * v[:, None] + factor * 6.28)
            wave = (
                1
                + 0.023 * np.cos(6 * g + 0.8)
                + 0.012 * np.cos(9 * g + 3.1)
                + 0.018 * np.sin(13 * g + 0.42)
            )
            return (
                a[:, None] * np.cos(theta)[..., None] + b[:, None] * np.sin(theta)[..., None]
            ) * wave[..., None]

        az = np.arange(cols)[None] * 2 * pi / cols
        shell = p[:, None] + form(az)
        noise = 0.135 * np.sin(4 * az + 11 * factor) + 0.064 * np.cos(9 * az - 9 * factor + v[:, None])
        tan_color = weight(
            tone + noise - 0.34 * gauss(v[:, None], 0.135) + 0.23 * smooth((v[:, None] - 0.65) / 0.35)
        )
        if self.h.who == "Senior":
            tan_color = weight(tan_color + 0.056)
        rgb = mix(self.base, self.warm, tan_color)
        uv = vec(np.arange(cols)[None] / cols * (0.5 + min(1.0, largest / 44.0)) + factor, v[:, None])
        self.shells.append((shell, rgb, uv))
        self.count += 1
        if self.detail == 0:
            return
        # Individual, tapered fibres follow but never coincide with the loft.
        num = max(3, int(fine * (2 + largest * 1.38) * (1 if self.detail >= 1 else 0.4)))
        rng = self.rng
        t = v[:, None]
        # Stratify the head of each comb stroke. Equal random intervals
        # deliberately avoid two roots being seeded on the very same line.
        start = rng.uniform(-0.06, 3.24, num)
        f0 = (-0.052 + 3.26 * (np.argsort(start) + 0.5 + 0.201 * np.sin(11 * start)) / num)[None]
        f = f0 + 0.128 * np.sin((3.5 + rng.random(num) * 5) * t + rng.random(num) * 2 * pi)
        amp = (rng.uniform(0.24, 0.995, num) ** 1.7) * fuzz
        airy = (rng.random(num) > 0.824) * rng.uniform(1.78, 10.26, num) * fuzz
        dist = amp + np.sin(pi * t) ** 1.7 * (airy + 0.66 * amp * np.cos(t * 7 + 8 * f0)) + 0.036
        offset = form(f)
        rr = unit(offset)
        paths = p[:, None] + offset + rr * dist[..., None]
        paths += tan[:, None] * ((rng.uniform(-9.0, 12.0, num) * smooth((t - 0.69) / 0.31))[..., None])
        # Finer secondary fibres keep the part from reading as thick wire.
        # A few airborne tips pick up a wider rim than dense inner hairs.
        rad = rng.uniform(0.028, 0.066, num) * np.sin(pi * (0.014 + 0.985 * t)) ** 0.46
        rad = rad * (1.0 + 0.44 * smooth((airy - 1.0) / 5.8))
        for j in range(num):
            k = rng.choice(3, p=(0.465, 0.431, 0.104))
            self.strands[k][0].append(paths[:, j])
            self.strands[k][1].append(rad[:, j])
            self.lock_index[k].append(len(self.shells) - 1)

    def comb(self, q):
        shaped = self._comb(q)
        if hasattr(self.h, "dressed_contour"):
            return self.h.dressed_contour(shaped, self.tag)
        return shaped

    def _comb(self, q):
        if self.tag == "Fringe ends":
            return q
        shape = self._sections(q)
        if not self.h.girl or self.tag in ("High pony", "Tendril cheek"):
            return shape
        # Open a window above the outer eye. Apply the same bend to
        # each strand and its supporting section, in the final head space.
        x, d, z = shape.T
        front = smooth((d - 55) / 55)
        if self.h.bob:
            # A few fine pieces follow the old line into the brow.
            lock = 0.45 if self.tag in ("Cheek curls", "Face framing") else 1
            veil = front * gauss(z + 60, 50) * gauss(x - 17, 47) * lock
            part = front * gauss(z + 93, 46) * gauss(x + 43, 28)
            edge = gauss(abs(x) - 132, 49) * gauss(z - 84, 40) * smooth((d + 114) / 93)
            return vec(
                x + 16.61 * veil - 5.85 * part - np.sign(x) * 3.89 * edge,
                d - 3.23 * veil + 9.86 * edge,
                z - 14.84 * veil - 6.89 * edge,
            )
        if self.tag == "Tendril left":
            # Carry the entire group around the greater arc of the temple.
            # The side lock must clear the moving cheek long before it
            # passes the earring and turns in towards the collar.
            lateral = gauss(z - 9.0, 36.2)
            swing = gauss(z - 104.0, 32.4)
            x = x + 14.6 * lateral + 5.51 * swing
            d = d + 9.32 * lateral + 2.08 * swing
        if self.tag == "Coiffure":
            # Comb the short side ends *over* the upper ear. The nape
            # and the return to the tie are left on the scalp.
            helix = smooth((abs(x) - 66.0) / 23.0) * gauss(d - 37.41, 25.65)
            helix *= smooth((z + 48.2) / 52) * smooth((63.0 - z) / 32.4)
            x = x + 2.58 * np.sign(x) * helix
            z = z - 19.2 * helix
        # Preserve the long loose tendrils, with the swept forelock
        # turning up and away to follow the lifted brow.
        sweep = front * gauss(x - 48, 45) * gauss(z + 36, 68)
        part = smooth((d - 34) / 78) * gauss(x - 13, 38) * gauss(z + 116, 46)
        bulk = smooth((d - 20) / 55) * gauss(x - 105, 44) * gauss(z + 28, 55)
        if self.tag in ("Face framing", "Loose part"):
            sweep *= 0.72
        contour = smooth((x - 67) / 64) * smooth((d + 56) / 151) * gauss(z + 15, 66)
        return vec(
            x + 20.4 * sweep + 0.51 * part - 5.06 * bulk - 14.26 * contour,
            d - 2.42 * sweep + 4.7 * part + 3.12 * bulk,
            z - 26.52 * sweep - 9.82 * part - 0.57 * bulk - 9.59 * contour,
        )

    def _sections(self, q):
        if self.tag in (
            "High pony",
            "Tendril cheek",
            "Loose part",
            "Windswept tips",
            "Silver undercut",
        ):
            return q
        x, d, z = self.sweep(q).T
        if self.h.who == "Host":
            from cuts import flatten_under_wrap

            return flatten_under_wrap(self.h, x, d, z)
        u = abs(x)
        if self.h.who == "Pony":
            # A feathered centre part. The outside locks cross the high arch
            # at the temple. Only a few shorter fibres end over the eye.
            if self.tag == "Face framing":
                root = gauss(z + 123.0, 35)
                end = smooth((z + 119.0) / 85.0)
                return vec(
                    x - 11.47 * root - 5.41 * end - 3.88 * gauss(z + 65.0, 30),
                    d + 6.3 * root + 0.81 * end,
                    z - 1.63 * root - 4.11 * end,
                )
            # Swept fringe: thinner at the ends, open over the left brow.
            # Move the entire upper comb (all lofts and fibres) together.
            lift = gauss(z + 131, 53) * gauss(x + 14, 72) * smooth((d - 20) / 79)
            arch = gauss(z + 85, 43) * gauss(x + 6, 42) * smooth((d - 36) / 66)
            flip = gauss(z + 22, 35) * smooth((x - 71) / 43) * smooth((d - 22) / 71)
            loose = gauss(x + 89, 39) * gauss(z + 55, 48) * smooth((d - 27) / 56)
            lag = gauss(z + 23, 36) * gauss(x + 93, 28) * smooth((d - 33) / 61)
            reveal = gauss(z + 39, 46) * gauss(x + 46, 41) * smooth((d - 38) / 53)
            side = gauss(z + 88, 33) * gauss(x + 39, 45) * smooth((d - 33) / 66)
            root = gauss(z + 137, 35) * gauss(x + 12, 64) * smooth((d - 18) / 47)
            glimpse = gauss(x - 49, 39) * gauss(z + 53, 47) * smooth((d - 41) / 52)
            crest = gauss(x + 83, 46) * gauss(z + 115, 69) * smooth((d + 94) / 115)
            rise = gauss(x + 97, 31) * gauss(z + 48, 63) * smooth((d + 81) / 106)
            fall = gauss(x + 114, 23) * gauss(z + 7, 26) * smooth((d + 34) / 94)
            curl = gauss(x + 129.0, 36) * gauss(z + 71.0, 82) * smooth((d + 54) / 118)
            swing = gauss(x + 123.0, 24) * gauss(z + 21.0, 42) * smooth((d - 4) / 88)
            # Clear the brow and open the pinna under the swept-up side.
            eyebrow = gauss(x + 76, 43) * gauss(z + 26.0, 57) * smooth((d - 34) / 53)
            ear = gauss(d - 33.0, 71.0) * smooth((u - 70) / 42) * gauss(z - 11.0, 42.0)
            part = gauss(x - 49.0, 41.0) * gauss(z + 43.0, 36.0) * smooth((d - 53) / 74)
            x = x - 7.8 * eyebrow + 8.3 * part
            d = d - 11.7 * eyebrow - 4.16 * part - 7.84 * ear
            z = z - 14.1 * eyebrow - 12.24 * part - 19.9 * ear
            return vec(
                x
                - 15.92 * curl
                + 8.31 * swing
                - 12.61 * lift
                + 7.76 * arch
                + 4.37 * flip
                + 1.961 * loose
                + 3.74 * lag
                - 24.46 * reveal
                - 9.72 * side
                - 9.86 * root
                + 23.9 * glimpse
                - 11.54 * crest
                - 6.79 * rise,
                d
                - 4.36 * lift
                + 4.24 * arch
                + 3.16 * loose
                + 6.84 * fall
                - 6.91 * reveal
                - 3.9 * side
                - 4.54 * glimpse
                - 3.87 * crest,
                z
                - 2.71 * lift
                - 6.24 * arch
                + 8.462 * flip
                + 5.127 * loose
                + 7.48 * fall
                - 4.981 * lag
                - 8.43 * reveal
                - 2.97 * side
                + 4.647 * root
                - 12.94 * glimpse
                - 8.74 * crest
                + 5.1 * rise
                + 5.4 * curl
                - 3.7 * swing,
            )
        if self.h.bob:
            if self.tag == "Temple ends":
                return q
            side = smooth((u - 92) / 42) * gauss(z - 17, 64)
            brow = gauss(z + 53, 63) * gauss(x + 43, 45) * smooth((d - 28) / 64)
            trim = gauss(x + 89, 24) * gauss(z - 19, 39) * smooth((d - 11) / 43)
            arch = gauss(x - 44, 48) * gauss(z + 44, 46) * smooth((d - 17) / 74)
            back = gauss(x + 146, 34) * gauss(z - 21, 67) * gauss(d - 47, 54)
            crescent = gauss(x + 107, 47) * gauss(z - 5.0, 63) * smooth((d - 1) / 64)
            hide = gauss(z + 51, 29) * smooth((x - 5) / 38) * smooth((d - 64) / 59)
            nape = smooth((z - 69) / 61.0) * smooth((-d + 31) / 127.0)
            temple = gauss(x + 87.0, 39.0) * gauss(z + 81, 63) * smooth((d - 21.0) / 84.0)
            # Hook the side waves behind the ear, letting the thin
            # front section travel across its upper edge. Limit the change
            # to ventral guide points so the nape keeps its round profile.
            pin = smooth((u - 77) / 24) * smooth((d + 123) / 166) * (1 - smooth((d - 43) / 37))
            lift = gauss(z - 24, 58) * smooth((z + 52) / 69)
            cover = gauss(z - 44.0, 47.0) * smooth((z + 28) / 48)
            cross = gauss(d - 44.0, 36.0) * smooth((u - 76) / 18)
            d = d - pin * (23.1 * lift + 34.23 * cover)
            z = z - 7.37 * cross * gauss(z - 6.0, 34) + 6.7 * cross * gauss(z - 66, 24)
            # Let a little forehead show under the side swept fringe,
            # especially in profile. Tuck the heavy ends into the temple.
            window = gauss(d - 97.0, 42) * gauss(z + 26, 45) * gauss(u - 96, 38.0)
            tip = gauss(z - 17.0, 25) * gauss(d - 58.0, 19) * gauss(u - 92.0, 13.0)
            x -= np.sign(x) * (5.96 * tip + 4.5 * window)
            d -= window * 10.6
            z -= window * 9.66
            return vec(
                x
                + np.sign(x) * 3.86 * side
                - 5.387 * crescent
                - 1.1 * hide
                - 17.86 * brow
                + 1.39 * trim
                + 10.32 * arch
                + 7.54 * back
                - 1.8 * temple,
                d
                - 4.94 * crescent
                - 1.96 * side
                - 7.41 * brow
                + 2.99 * trim
                - 4.29 * arch
                + 3.6 * back
                + 8.46 * nape
                + 3.72 * temple,
                z
                - 5.13 * side
                - 2.867 * crescent
                - 10.36 * hide
                - 7.3 * brow
                + 1.61 * trim
                - 6.1 * arch
                - 3.4 * back
                - 7.24 * nape
                - 1.93 * temple
                + gauss(x + 32.0, 16) * gauss(z + 201.0, 21) * gauss(d - 35.0, 22.0) * 4.1,
            )
        if self.h.who == "Senior":
            peak = gauss(x + 21, 47) * gauss(z + 99, 44) * gauss(d - 57, 87)
            return vec(x - 3.43 * peak, d + 6.323 * peak, z - 7.631 * peak)
        if self.h.who == "Junior":
            fall = gauss(z + 82, 48) * smooth((d - 68) / 61) * gauss(x - 34, 47)
            open_up = gauss(x - 38, 45) * gauss(z + 56, 27) * smooth((d - 72.0) / 51)
            crown = smooth((-z - 125) / 83) * gauss(x + 2, 101)
            ear = gauss(z + 4, 41) * smooth((u - 69) / 59) * gauss(d - 34, 57)
            return vec(
                x - 7.36 * fall + 5.22 * open_up - np.sign(x) * 4.14 * ear,
                d - 3.53 * fall - 5.83 * open_up + 4.06 * ear,
                z + 6.32 * fall - 8.61 * open_up + 8.1 * crown - 1.95 * ear,
            )
        return vec(x, d, z)

    def sweep(self, q):
        if self.tag == "Cheek curls":
            x, d, z = q.T
            curve = smooth((abs(x) - 68) / 33) * gauss(z - 17, 33)
            return vec(x - np.sign(x) * 2.89 * curve, d - 5.84 * curve, z - 1.22 * curve)
        if self.tag in ("Crown wisps", "Parting", "Root feathering", "Whorl", "Hairline veil"):
            return q
        if self.h.who == "Pony":
            x, d, z = q.T
            if self.tag.startswith("Tendril"):
                side = smooth((x - 23) / 64) * smooth((z + 21) / 51)
                offset = gauss(z - 56, 27.0)
                return vec(x - 21.3 * side + 7.24 * offset, d - 6.94 * side + 2.14 * offset, z + 4.61)
            bang = smooth((d - 67) / 59) * smooth((z + 123) / 89)
            reveal = smooth((x - 9) / 36) * smooth((z + 132) / 79) * smooth((d - 56) / 74)
            if self.tag == "Face framing":
                return vec(
                    x + 2.13 * smooth((z + 108) / 78), d - 3.5 * smooth((z + 111) / 76), z + 4.73
                )
            soft = smooth((-z - 41) / 147.0)
            temple = smooth((z + 111) / 74) * smooth((41 - z) / 46) * smooth((abs(x) - 86) / 54)
            return vec(
                x * (1 - 0.073 * soft - 0.047 * temple)
                - 12.2 * soft
                + 6.44 * bang * smooth((x + 8) / 40)
                + 8.23 * reveal,
                d - 10 * bang - 16 * soft * smooth((d - 31) / 65),
                z - 6.21 * bang - 9.71 * reveal + 9.83 * soft - 6.13 * temple,
            )
        if self.h.who in ("Senior", "Junior", "Lead", "Host"):
            x, d, z = q.T
            u = abs(x)
            if self.h.who == "Junior":
                fringe = smooth((d - 56) / 84) * smooth((z + 135) / 116)
                sweep = fringe * smooth((u - 2) / 72)
                z = z - sweep * (7.36 + 4.2 * smooth(x / 67)) - 16.2 * fringe
                x = x + np.sign(x) * (sweep * (6.0 + 3.0 * smooth(x / 41)))
                d = d - fringe * 4.1
                z = z + 11 * smooth((-z - 117) / 79)
                # Tuck the undergrowth behind the pinna. Keep an arc
                # on each side of the part through three-quarter views.
                glint = gauss(z + 38, 64) * smooth((u - 89) / 56) * smooth((d + 49) / 87)
                trim = smooth((-d + 7) / 89) * smooth((z + 91) / 132) * smooth((u - 59) / 65)
                x = x * (1.0 - 0.073 * glint - 0.186 * trim)
                d = d + 9.83 * trim
                z = z - 9.36 * glint - 14.81 * trim
                # A curved silhouette behind the brighter temple waves.
                border = smooth((np.abs(x) - 74.0) / 53.0)
                rear = 1.0 - smooth((d - 2.0) / 71.0)
                temple = gauss(z + 19, 51)
                crown = gauss(z + 139, 61)
                x = x * (1.0 - border * rear * (0.096 + 0.132 * crown + 0.193 * temple))
                z = (
                    z
                    + border * rear * (4.7 * temple + 5.3 * crown)
                    - 4.31 * gauss(z + 123, 57) * gauss(x - 4, 49)
                )
            if self.h.who == "Senior":
                crown = smooth((-z - 69) / 84)
                back = smooth((-d - 18) / 90)
                tuck = smooth((z - 22) / 63) * back
                x = x * (1.0 - 0.113 * smooth((u - 79) / 44) - 0.102 * crown)
                d = d * (1.0 - 0.252 * back - 0.216 * crown * smooth((d - 17) / 94)) + 21 * tuck
                z = z + 15.8 * crown - 7.31 * smooth((d - 42) / 63) * gauss(z + 54, 42)
            if self.h.who == "Host":
                z = z + smooth((-z - 65) / 71) * 4 - smooth((z - 15) / 25) * smooth(d / 44) * 6.0
                d = d + 12.63 * smooth((z - 19.0) / 62) * smooth((-d - 24) / 76)
                x = x * (1.0 + 0.097 * gauss(z + 29, 52) * smooth((u - 60) / 46))
            if self.h.who in ("Lead", "Junior"):
                lead = self.h.who == "Lead"
                bend = smooth((z - 19.0) / 84.0) * smooth((-d - 17) / 60.0)
                x = x * (
                    1
                    + 0.077 * gauss(z + 24, 66) * smooth((u - 82) / 37.0)
                    - 0.074 * smooth((-z - 85) / 85)
                )
                d = d * (1.0 - (0.104 if lead else 0.055) * smooth((-d - 36) / 101))
                d -= (22.38 if lead else 13.6) * smooth((d - 78.0) / 68.0) * smooth((-z + 8.0) / 101)
                d += bend * (37.47 if lead else 39.66)
                z = z + smooth((-z - 93) / 85) * 6.6 + bend * (1.3 if lead else 5.1)
                if lead:
                    z -= smooth((z - 47) / 58) * gauss(x, 54) * smooth((-d - 12) / 92) * 6.13
            ear = smooth((u - 68) / 28) * smooth((17 - d) / 36) * smooth((z + 26) / 66)
            side = smooth((u - 54) / 34) * smooth((z + 7) / 85)
            nape = smooth((z - 16) / 97) * smooth((-d + 62) / 128)
            return vec(x * (1 - 0.102 * side - 0.047 * nape), d - 28.7 * ear + 6.3 * nape, z)
        if self.h.who != "Bob":
            return q
        if self.tag == "Face framing":
            x, d, z = q.T
            end = smooth((z + 98) / 74)
            return vec(x - 3.7 * end, d - 5.0 * end, z - 3.6 * end)
        x, d, z = q.T
        u = abs(x)
        # Part, flyaways, nape and tuck are transformed in exactly the
        # same rest space as the lofts they grew on.
        root = smooth((-z - 91) / 83) * gauss(x + 24, 65) * smooth((d + 105) / 157)
        crown = gauss(z + 186, 36) * gauss(d - 16, 41)
        region = smooth((u - 90) / 31) * smooth((74 - d) / 40) * gauss(z - 37, 62)
        swept = smooth((u - 68) / 62) * smooth((d + 58) / 61) * gauss(z - 94, 24)
        fringe = smooth((d - 69) / 59) * smooth((z + 118) / 81)
        part = smooth((-z - 126) / 61) * gauss(x + 16, 29) * smooth((d + 82) / 123)
        reveal = fringe * smooth((x + 18) / 31) * (1 - smooth((x - 70) / 38))
        h = smooth((-z - 27) / 151)
        tuck = smooth((z - 37) / 87)
        return vec(
            x * (1.0 - 0.089 * h - 0.079 * tuck - 0.046 * gauss(z - 32, 59) * smooth((u - 87) / 79))
            + root * (0.086 * d - 14)
            + 9.84 * fringe * smooth((x + 22) / 54)
            + 13.1 * reveal,
            d * (1.0 - h * 0.06)
            - root * 9.4
            - 19.14 * region
            + 12.4 * swept
            - 9.65 * fringe
            - 2.14 * tuck,
            z
            + root * 5
            + 4.95 * h
            - 8.76 * crown
            - 3.18 * swept
            - 5 * fringe
            - 18.4 * reveal
            + 2.76 * part
            - 17.2 * smooth((z - 80) / 60) * smooth((u - 32) / 96)
            - 5 * tuck
            + gauss(z + 175, 27) * gauss(x + 42, 28) * 4.41,
        )

    def finish(self):
        if hasattr(self.h, "comb_locks"):
            self.h.comb_locks(self)
        vs = []
        colors = []
        fs = []
        uv = []
        start = 0
        for q, c, u in self.shells:
            vs.append(q.reshape(-1, 3))
            colors.append(c.reshape(-1, 3))
            uv.append(u.reshape(-1, 2))
            fs.extend((np.asarray(grid(*q.shape[:2], flip=True)) + start).tolist())
            start += q.size // 3
        if not vs:
            return
        ob = self.h.mesh(
            self.tag, self.comb(np.vstack(vs)), fs, self.color, np.vstack(colors), 0, self.parent, False
        )
        data = ob.data
        index = np.empty(len(data.loops), np.int32)
        data.loops.foreach_get("vertex_index", index)
        tex = data.uv_layers.new(name="Comb")
        tex.data.foreach_set("uv", np.vstack(uv)[index].astype("f").ravel())
        tracks = []
        for (paths, radii), color, labels in zip(
            self.strands, [self.base, self.warm, self.light], self.lock_index
        ):
            mat = filament(color, self.h.who)
            fibers = hcurves(
                self.h,
                [self.comb(path) for path in paths],
                radii,
                mat,
                self.parent,
                self.tag + " | strands",
            )
            if fibers:
                tracks.append((fibers, labels, [len(p) for p in paths]))
        if not hasattr(self.h, "grooms"):
            self.h.grooms = []
        self.h.grooms.append((self.tag, ob, [q.shape[:2] for q, *_ in self.shells], tracks))
        return ob


def bob(g):
    h = g.h
    g.cap(
        [
            (0, -127),
            (20, -103),
            (35, -96),
            (57, -45),
            (65, -21),
            (74, -13),
            (83, -6),
            (93, 8),
            (120, 61),
            (154, 77),
            (180, 73),
        ],
        3.0,
    )
    # The lower unbroken mass tucks back to the nape. The cheeks and earlobes
    # are exposed, including at the profile camera.
    t = np.linspace(-pi, pi, 96, endpoint=False)[None]
    z = np.linspace(-186.0, 140.0, 90)[:, None]
    table = [
        (-186, 9, 0, -41),
        (-174, 55, 14, -98),
        (-151, 82, 27, -134),
        (-110, 111, 34, -156),
        (-65, 129, 31, -169),
        (-29, 140, 29, -178),
        (14, 151, 31, -187),
        (55, 158, 24, -184),
        (86, 151, 14, -167),
        (114, 129, 3, -138),
        (135, 91, -21, -105),
        (140, 32, -54, -79),
    ]
    width, front, back = sample(table, z)
    x = width * np.sin(t)
    d = (front + back) * 0.5 + (front - back) * 0.5 * np.cos(t)
    d += 24 * np.sin(t) ** 2 * np.maximum(0, np.cos(t)) * smooth((112 - z) / 87)
    d -= 59 * smooth((z + 87) / 82) * (1 - smooth((z - 73) / 48)) * smooth((np.cos(t) + 0.573) / 0.98)
    d -= 61 * smooth((z - 31) / 100) * smooth((91 - abs(x)) / 68) * smooth((np.cos(t) + 0.2) / 0.81)
    h.panel(
        "Turned-under bob",
        vec(
            x * (1 - 0.073 * smooth((z - 41) / 94)),
            d + 8.41 * smooth((z - 49) / 73),
            z - 12.84 * smooth((z - 67) / 68),
        ),
        g.dark,
        caps=True,
    )
    # Two depths of broad waves flow down the back, offset at the hem.
    for layer, count in [(0, 15), (1, 17)]:
        for j, a in enumerate(np.linspace(1.566 + layer * 0.07, 2 * pi - 1.566 - layer * 0.105, count)):
            k = cos(9.21 * j + layer * 3.25)
            sign = 1 if a < pi else -1
            twist = sign * (0.139 + 0.165 * k)
            bias = layer * 6 + k * 3.69

            def point(z, r, rx, rd, off=0):
                return [
                    (rx + bias) * sin(a + off),
                    (rd + bias) * cos(a + off) - 22,
                    z,
                    r * (1 - 0.51 * layer),
                ]

            keys = [
                (-21 + 12 * k, 28 * cos(a), -176, 5),
                point(-188 + 1 * layer + 5 * k, 28, 34, 41, -0.12),
                point(-161 + 7 * k, 35, 83, 93),
                point(-101 + 13 * k, 37, 122, 128, twist * 0.55),
                point(-36 + 17 * k, 37, 141, 144, twist),
                point(27 + 20 * k, 40, 154, 157, -twist * 0.49),
                point(74 + 21 * k, 36, 149, 151, -twist * 0.52),
                point(112 + 8 * k, 31, 121, 124, twist * 0.21),
                point(133 + 4 * k, 23, 83, 72, twist * 0.55),
                point(142 - 5 * k, 0.18, 46, 34, twist),
            ]
            g.lock(
                keys,
                0.51 if not layer else 0.52,
                [(0.0, 0.0, -1.0), (sin(a), cos(a), -0.36), (sin(a), cos(a), 0.29), (0.12, 0.0, 1.0)],
                0.32 + 0.21 * k + 0.06 * layer,
                0.352 * k,
                1.24,
            )
    # The ear tuck and top sweep are separate guides; fine temples stay close
    # to the face while the curved silhouette clears them.
    for s in [-1, 1]:

        def L(points, depth=0.42, tone=0.38, n=(0.566, 0.84, -0.203), fine=1.0, fuzz=1.0):
            q = []
            for x, d, v, w in points:
                if max(p[0] for p in points) > 106 and v < 112:
                    a = smooth((v + 113) / 118) * (1 - smooth((v - 68) / 51))
                    d -= a * (54 + 0.216 * d)
                    d -= smooth((65 - d) / 48) * smooth((-v - 81) / 73) * 18
                x += s * 3.9 * np.sin(0.025 * (v + 7.0)) if x > 66 else 0
                v += smooth((-v - 155) / 36) * 4
                q.append((s * x, d, v, w))
            g.lock(q, depth, (n[0] * s, *n[1:]), tone, fine=fine, fuzz=fuzz)

        part = s * -27
        shift = s * 3.25
        L([(77, 53, -69, 13), (87, 61, -24, 9), (91, 51, 5, 5), (93, 45, 31, 0.13)], 0.34, 0.15)
        L(
            [
                (11, 42, -169, 21),
                (74, 83, -149, 42),
                (92, 79, -88, 42),
                (97, 71, -54, 32),
                (97, 51, -23, 28),
                (106, 27, -12, 21),
                (111, -6, -6, 14),
                (116, -20, 35, 0.35),
            ],
            0.47,
            0.21,
        )
        L(
            [
                (103, 0, -58, 20),
                (124, 12, -15, 24),
                (121, 14, 16, 23),
                (113, 21, 66, 28),
                (96, 31, 99, 19),
                (61, 55, 89, 0.22),
            ],
            0.63,
            0.34,
        )
        L(
            [
                (part, 48, -157, 7),
                (43, 55, -175 + shift, 33),
                (99, 52, -125, 39),
                (128, 53, -65, 38),
                (153, 43, 2, 36),
                (152, 27, 65, 37),
                (123, 24, 99, 31),
                (96, 25, 118, 16),
                (72, 41, 108, 0.35),
            ],
            0.581,
            0.28,
        )
        L(
            [
                (part, 51, -163, 8),
                (24, 54, -190 + shift, 29),
                (96, 69, -146 + shift, 35),
                (124, 60, -95, 33),
                (143, 58, -33, 32),
                (164, 45, 18, 28),
                (164, 36, 50, 21),
                (152, 31, 84, 13),
                (132, 29, 102, 0.28),
            ],
            0.433,
            0.522,
        )
        L(
            [
                (part, 58, -166, 12),
                (16, 52, -194 + shift, 27),
                (69, 65, -172, 29),
                (98, 82, -135, 37),
                (118, 82, -85, 37),
                (134, 77, -36, 27),
                (150, 61, -3, 19),
                (168, 47, 17, 7),
                (174, 45, 48, 0.14),
            ],
            0.494,
            0.33,
        )
        L(
            [
                (part, 71, -149, 11),
                (24, 96, -171 + shift, 33),
                (69, 102, -139, 39),
                (87, 95, -106, 31),
                (100, 86, -62, 26),
                (111, 76, -34, 21),
                (124, 65, -14, 13),
                (147, 57, -4, 0.14),
            ],
            0.47,
            0.52,
        )
        L(
            [
                (part, 68, -162, 11),
                (3, 81, -183 + shift, 19),
                (55, 97, -153, 31),
                (85, 103, -105, 28),
                (97, 102, -73, 24),
                (110, 94, -40, 17),
                (140, 77, -14, 8),
                (161, 66, 7, 0.14),
            ],
            0.51,
            0.355,
        )
        L(
            [
                (part, 69, -166, 7),
                (16, 85, -178, 18),
                (74, 112, -111, 17),
                (92, 103, -65, 13),
                (117, 93, -24, 7),
                (145, 77, -10, 2),
                (155, 62, 1, 0.08),
            ],
            0.32,
            0.62,
            fuzz=1.47,
        )
        L(
            [
                (75, 103, -83, 5),
                (82, 96, -58, 6),
                (96, 85, -32, 6),
                (112, 60, -27, 3),
                (135, 41, -27, 0.1),
            ],
            0.44,
            0.48,
        )
        L(
            [
                (129, 56, -22, 7),
                (151, 65, 11, 11),
                (150, 54, 54, 12),
                (132, 47, 87, 10),
                (107, 53, 98, 5),
                (91, 56, 90, 0.1),
            ],
            0.385,
            0.39,
        )
        L(
            [
                (120, 57, -72, 3),
                (159, 61, -17, 5),
                (181, 30, 25, 5),
                (174, 19, 67, 4),
                (147, 31, 97, 0.1),
            ],
            0.45,
            0.45,
            fuzz=1.69,
        )
        L([(132, 2, 50, 3), (121, 19, 91, 6), (95, 32, 107, 4), (78, 49, 104, 0.12)], 0.39, 0.61)
        for j in range(4):
            o = j * 16.0
            raw = [
                (part + s * j, 35 - o * 0.88, -166 + j, 4),
                (30 + j * 5, 28 - o, -189 + j * 8 + shift, 23 - j),
                (88 + j * 4, 35 - o, -152 + 7 * j, 31 - j * 2),
                (118 + j * 5, 24 - o, -105 + 6 * j, 28 - j),
                (129 + j * 7, 12 - o, -59 + 5 * j, 28 - j),
                (144 + j * 3, -29 - o, 4 + 3 * j, 27 - j * 2),
                (148 - j * 3, -38 - o * 0.77, 48 + 6 * j, 28 - j * 3),
                (125 - j * 2, -24 - o * 0.5, 85 + 6 * j, 18 - j * 2),
                (94 - j * 3, -3 - o * 0.36, 101 + 4 * j, 9 - j),
                (78 - j * 4, 27 - o * 0.3, 92 + 8 * j, 0.11),
            ]
            g.lock(
                [(s * x, d, z, w) for x, d, z, w in raw],
                0.523,
                [(0, 0, -1), (s, 0, -0.44), (s, 0, 0.18), (s * 0.41, 0, 1)],
                0.35 + 0.12 * j,
                0.42 * s,
            )
        for j in range(3):
            off = 7 * j
            q = [
                (14 + off, 28 + off, -181 + shift, 5),
                (79 + off, 36 + off, -166 + off, 10),
                (117 + off, 26 + off, -106 + off, 15),
                (144, -26 + off, -41 + off, 13),
                (154 + off, -57 + off, 19 + off, 13 - j * 2),
                (146 + off, -54 + off, 77 + off, 11 - j * 2),
                (113 + off, -27 + off, 110 + off * 0.65, 8 - j * 2),
                (86 + off, 6 + off, 117 + off * 0.3, 0.1),
            ]
            g.lock(
                [(s * x, d, z, w) for x, d, z, w in q],
                0.58,
                (s, 0.29, -0.45),
                0.49 + j * 0.09,
                0.331 * s,
                fuzz=1.567,
            )
        L(
            [
                (part, 79, -153, 6),
                (25, 106, -173 + shift, 13),
                (68, 109, -141, 15),
                (97, 102, -98, 19),
                (122, 98, -57, 15),
                (145, 98, -23, 9),
                (148, 95, -3, 6),
                (136, 84, 14, 0.13),
            ],
            0.489,
            0.52,
            fuzz=1.3,
        )
        L(
            [
                (part, 79, -147, 6),
                (18, 82, -176 + shift, 16),
                (69, 98, -153, 20),
                (101, 113, -86, 19),
                (119, 101, -45, 13),
                (132, 91, -30, 7),
                (149, 69, -23, 0.12),
            ],
            0.56,
            0.4,
            fuzz=1.6,
        )
        for j in range(5):
            z = 3 * j
            L(
                [
                    (part, 74, -146, 5),
                    (12 + z, 106, -171 + shift, 8),
                    (63, 121, -138 + z, 11 - j),
                    (90 + z, 123, -85 + z, 9 - j),
                    (108 + z, 111, -49 + z, 8 - j),
                    (134 + z, 109, -28 + z, 4 - j * 0.75),
                    (165 + z, 74, -1 + z * 2, 0.11),
                ],
                0.431,
                0.53 + 0.08 * s,
                fuzz=1.93,
            )
    L = g.lock
    # Split wispy fringe. The open triangular window on the forehead
    # continues all the way to skin at the part.
    L(
        [
            (-29, 69, -146, 9),
            (-54, 103, -152, 20),
            (-76, 115, -117, 19),
            (-93, 102, -74, 17),
            (-108, 91, -47, 12),
            (-127, 86, -27, 6),
            (-139, 81, -22, 0.1),
        ],
        0.48,
        (-0.64, 1, -0.25),
        0.36,
    )
    L(
        [
            (-21, 70, -149, 6),
            (-34, 109, -143, 19),
            (-58, 127, -104, 14),
            (-74, 121, -66, 10),
            (-83, 109, -44, 6),
            (-104, 89, -33, 0.08),
        ],
        0.36,
        (-0.5, 0.93, -0.21),
        0.51,
    )
    L(
        [
            (-24, 82, -141, 5),
            (-34, 116, -121, 10),
            (-48, 133, -86, 6),
            (-64, 131, -59, 3),
            (-81, 113, -42, 0.14),
        ],
        0.29,
        (-0.37, 1, -0.22),
        0.35,
    )
    L(
        [
            (-28, 47, -163, 6),
            (6, 81, -181, 23),
            (43, 109, -152, 27),
            (73, 119, -100, 24),
            (89, 114, -65, 17),
            (106, 103, -43, 9),
            (124, 92, -28, 0.15),
        ],
        0.52,
        (0.44, 0.87, -0.24),
        0.42,
    )
    L(
        [
            (-26, 73, -155, 8),
            (-5, 105, -160, 20),
            (21, 141, -126, 24),
            (46, 143, -82, 19),
            (59, 137, -62, 13),
            (84, 121, -44, 6),
            (104, 105, -36, 0.12),
        ],
        0.462,
        (0.22, 0.95, -0.15),
        0.48,
    )
    # Carry the part over each temple and out past the cheek.
    for s in (-1, 1):
        for j in range(4):
            a = j * 4.71
            L(
                [
                    (-24, 45, -180, 3),
                    (-19 + s * (26 + a), 82, -185 + 0.32 * a, 7),
                    ((51 + a) * s, 107, -155 + 1.34 * a, 6.42),
                    ((78 + a) * s, 118, -106 + 0.73 * a, 5.17),
                    ((91 + a) * s, 115, -67 + 0.48 * a, 3.58),
                    ((108 + a) * s, 91, -32 + 0.3 * a, 1.85),
                    ((132 + a) * s, 64, -9, 0.093),
                ],
                0.361,
                (0.35 * s, 0.89, -0.38),
                0.372 + 0.043 * j,
                fine=1.49,
                fuzz=0.878,
            )
    face = Groom(h, 2467, "Face framing")
    for j in [-1, 0, 1]:
        u = j * 3
        face.lock(
            [
                (-24 + u * 0.4, 92, -147, 3),
                (-27 + u, 124, -127, 4),
                (-25 + u, 138, -102, 3.32),
                (-21 + u, 145, -76, 2.21),
                (-14 + u * 1.44, 147, -50, 0.967),
                (-7 + u * 1.74, 141, -35, 0.573),
                (3 + u * 2.46, 132, -25 + j, 0.045),
            ],
            0.355,
            (0, 1, -0.13),
            0.46 + 0.062 * j,
            fine=2.2,
        )
        face.lock(
            [
                (-24, 82, -152, 5),
                (-19 + u, 117, -136, 7),
                (-11 + u, 143, -109, 8),
                (0 + u, 147, -79, 6),
                (13 + u, 146, -53, 3.78),
                (27 + u * 0.9, 142, -34, 1.86),
                (43 + u * 0.7, 131, -26 - j, 0.081),
            ],
            0.473,
            (0, 1, -0.13),
            0.368 - 0.041 * j,
            fine=2.04,
        )
        face.lock(
            [
                (-21, 70, -152, 4),
                (-11 + u, 114, -140, 8),
                (1 + u, 143, -117, 9),
                (20 + u, 149, -85, 7),
                (37 + u, 143, -59, 3.72),
                (55 + u * 1.17, 135, -41, 2.06),
                (76 + u * 1.36, 115, -33, 0.153),
            ],
            0.47,
            (0.18, 1, -0.24),
            0.54 + 0.048 * j,
            fine=1.55,
        )
    face.finish()

    # Split at the cheekbone, tuck over the tragus and curl behind the
    # pearl. The temporal pieces are lofted separately so the side view
    # retains the gap between the ear and the remainder of the bob.
    wings = Groom(h, 1062, "Cheek curls")
    for s in (-1, 1):

        def sweep(points, tone, deep=0.455, twist=0.05, **kw):
            wings.lock(
                [(s * x, d, z, r) for x, d, z, r in points],
                deep,
                [(s * 0.53, 1, -0.09), (s * 0.53, 1.0, -0.07), (s * 0.54, 0.9, 0.09), (s, -0.04, 0.13)],
                tone,
                spiral=twist,
                **kw,
            )

        sweep(
            [
                (28, 112, -125, 8),
                (62, 108, -99, 15),
                (84, 90, -53, 17),
                (97, 73, -21, 14),
                (107, 57, 1, 13),
                (120, 41, 11, 12),
                (135, 31, 24, 10),
                (140, 18, 45, 6),
                (131, 11, 68, 2.8),
                (116, 23, 75, 0.18),
            ],
            0.281,
            0.569,
            fine=1.82,
        )
        sweep(
            [
                (47, 98, -139, 5),
                (73, 91, -97, 18),
                (91, 86, -54, 16),
                (107, 72, -26, 15),
                (127, 51, -4, 17),
                (141, 38, 19, 16),
                (140, 25, 53, 14),
                (127, 22, 78, 9),
                (103, 32, 92, 5),
                (89, 43, 88, 0.16),
            ],
            0.383,
            0.643,
            0.41,
            fine=1.61,
        )
        sweep(
            [
                (52, 76, -136, 6),
                (92, 61, -93, 23),
                (113, 56, -43, 19),
                (133, 49, -18, 21),
                (149, 33, 18, 19),
                (151, 36, 57, 15),
                (129, 34, 88, 12),
                (118, 37, 91, 0.41),
            ],
            0.32,
            0.63,
        )
        for j in range(6):
            k = np.sin(j * 2.618 + 0.16 * s)
            f = (j - 2) * 2.21
            sweep(
                [
                    (51, 122, -103, 1),
                    (73 + f, 117, -75, 3.69 + k),
                    (89 + f, 95, -38 + k * 4, 5.1),
                    (96 + f, 81, -17 + k * 6, 5 + k),
                    (111 + f, 64, 1.0 + k * 7, 3.0 + 0.8 * k),
                    (126 + f, 46, 9 + 6 * k, 2),
                    (139 + f, 34, 24 + 5 * k, 0.96),
                    (141 + f, 38, 49 + 8 * k, 0.04),
                ],
                0.452 + k * 0.096,
                0.478,
                0.21,
                fine=1.97,
                fuzz=0.76,
            )
        for j in range(4):
            k = np.sin(j * 1.4 + s * 2.49)
            sweep(
                [
                    (62, 103, -69, 1),
                    (80 + k * 2, 87, -41, 3.21),
                    (89 + k * 1.8, 69, -15, 3.66),
                    (93 + k * 2.4, 55, 3, 2.4),
                    (95 + k * 2.4, 51, 12, 1.14),
                    (97 + k * 1.1, 49, 22 + k * 9, 0.06),
                ],
                0.442 + 0.067 * k,
                0.473,
                0.31,
                fine=2.0,
                fuzz=0.41,
            )
    # A fine broken line at the part; vary the spacing and taper so the
    # front fringe reads as combed hair through a turn, not as one bevel.
    for j in range(8):
        k = np.sin(j * 1.45)
        f = 0.891 * j
        wings.lock(
            [
                (-24 + f * 0.22, 89, -166, 1.6),
                (-10 + f * 1.32, 132, -143, 2.19 + k),
                (19 + 2.3 * f, 151, -96 + 2 * f, 1.73),
                (41 + 3.1 * f, 147, -60 + 1.5 * f, 1.212),
                (62 + 3.1 * f, 132, -38 + 4 * k, 0.714),
                (83 + f * 1.21, 110, -30 + 4 * k, 0.06),
            ],
            0.441,
            (0.25, 0.96, -0.32),
            0.452 + 0.18 * k,
            fine=2.51,
            fuzz=0.57,
        )
    for j in (0, 1):
        k = np.sin(j * 1.24)
        f = 4.14 * j
        wings.lock(
            [
                (-17 + f * 0.21, 79, -151, 2.4),
                (-20 - f * 0.84, 119, -135 + 4 * k, 2.7 + k),
                (-21 - f * 0.71, 134, -98, 1.4 + k),
                (-16 - f * 1.44, 141, -64 + 6 * k, 0.68),
                (-8 - f * 1.83, 136, -46 + 6 * k, 0.467),
                (3 - f * 2.51, 129, -33 - j * 0.74, 0.051),
            ],
            0.55,
            (-0.31, 0.893, 0.01),
            0.343 + k * 0.143,
            fine=2.42,
            fuzz=0.46,
        )
    for j in range(5):
        k = j / 4
        f = sin(4.52 * j)
        path = [
            (-22, 82, -152, 3.24),
            (-21 + 12 * k, 131, -141, 4.51),
            (-19 + 22 * k, 158, -109 + 2 * k, 4.69),
            (-14 + 30 * k, 164, -79 - 6 * k, 3.817),
            (1 + 35 * k, 163, -52 - 7 * k, 2.431),
            (18 + 34 * k, 151, -37 - 5 * k, 1.347),
            (34 + 31 * k, 134, -33 - 4 * k, 0.119),
        ]
        wings.lock(
            [(x + 1.2 * f, d + 2.61 * f, z + 2 * f, r * (1.0 + 0.276 * f)) for x, d, z, r in path],
            0.573,
            (0.16, 0.87, -0.27),
            0.62 + 0.154 * f,
            fine=2.16,
            fuzz=0.716,
        )
    # Two or three fine strands emerge from behind the main side piece
    # and turn under the cheek. Keep the pearl unobstructed at three quarters.
    for s in (-1, 1):
        for j in range(6):
            a = sin(j * 1.651)
            k = j / 5.0
            p = [
                (72, 87, -61, 3.69),
                (83, 86, -28 + 5 * k, 4.11),
                (89 + k * 3, 74, -7 + 4 * k, 3.88),
                (90 + 2 * k, 68, 16 + 2 * k, 2.17),
                (87 + 3 * k, 65, 32 + 4 * k, 1.844),
                (84 + 3 * k, 62, 41 + 5 * k, 0.856),
                (84 + k, 56, 46 + 7 * k, 0.057),
            ]
            wings.lock(
                [
                    (s * (x + 0.917 * a), d + 1.94 * a, z - 1.46 * a, w * (0.923 + 0.166 * a))
                    for x, d, z, w in p
                ],
                0.636,
                (s * 0.486, 0.882, 0.0),
                0.418 + 0.112 * a,
                0.154 * a,
                fine=1.84,
                fuzz=0.462,
            )
    for j in range(5):
        k = sin(j * 4.12)
        v = j * 0.091
        wings.lock(
            [
                (-78, 81, -68, 1.0),
                (-84, 82, -37, 2.12),
                (-86, 82, -11, 2.48),
                (-88 - 1.7 * k, 78, 14, 2.61 + k * 0.353),
                (-88 - 1.9 * k, 72, 28, 1.929),
                (-85.6 - 1.88 * k, 69, 39, 1.1),
                (-79 - 4 * k, 66, 55 + 6 * k, 0.049),
            ],
            0.58,
            (-0.51, 0.81, 0.11),
            0.352 + v,
            0.151 * k,
            fine=1.71,
            fuzz=0.38,
        )
    # Fine, slightly uneven ends where the light passes the nape.
    for s in (-1, 1):
        for j in range(9):
            k = sin(4.63 * j)
            m = cos(5.18 * j)
            f = j / 8
            raw = [
                (39, 84, -121, 2.27),
                (91, 87, -119, 4.161),
                (128 + f * 7, 66, -76 + 6 * k, 5.54),
                (153 + f * 15, 67 - 32 * f, -27 - 11 * k, 4.71),
                (165 + 7 * k, 44 - 9 * f, 16 - 9 * m, 3.1),
                (156 + 10 * k, 22 - 18 * f, 58 + 10 * m, 2.81),
                (127 + 12 * k, 11 - 31 * f, 92 + 14 * m, 2.24),
                (89 + 14 * k, -12 - 15 * f, 118 + 9 * m, 1.51),
                (68 + 7 * k, -24, 115 + 7 * m, 0.098),
            ]
            wings.lock(
                [(s * x, d, z, r * (0.81 + 0.36 * m)) for x, d, z, r in raw],
                0.67,
                [(s, 0.28, -0.24), (s, 0.27, 0.22), (s * 0.38, 0.15, 1.0)],
                0.527 + 0.113 * k,
                0.68 * k,
                fine=1.85,
                fuzz=0.846,
            )
    # Rounded comb marks soften the break at the top of the short cut.
    # The roots start inside the first part and only the ends emerge.
    for j in range(11):
        q = j / 10.0
        r = sin(3.679 * j)
        f = cos(5.315 * j)
        s = 1.0 if j % 2 else -1.0
        v = 3.8 * j
        wings.lock(
            [
                (-31 + 2.6 * r, 42 + v * 0.546, -183, 1.8),
                (-31 + s * 6, 51 + v, -191 - 1.52 * r, 4.23),
                (-31 + s * (18 + 9 * q), 53 + v, -199 - 2.41 * r, 6.5),
                (-30 + s * (36 + 16 * q), 49 + v, -199 + 3.91 * f + 7 * q, 6.56),
                (-26 + s * (59 + 9 * q), 47 + v, -189 + 9 * q + 4 * f, 4.61),
                (-26 + s * (82 + 11 * q), 53 + v, -165 + 11 * q, 3.14),
                (-25 + s * 101, 60 + v, -146 + 9 * q, 0.18),
            ],
            0.51,
            [(0, 0.13, -1), (s * 0.81, 0.34, -0.62)],
            0.361 + 0.192 * f,
            0.477 * r,
            fine=1.862,
            fuzz=1.09,
        )
    wings.finish()
    temple = Groom(h, 5187, "Temple ends")
    for s in (-1.0, 1.0):
        for j in range(6):
            a = sin(2.983 * j + 0.41 * s)
            b = cos(3.53 * j)
            f = j / 5
            locks = [
                (58, 109, -86, 1.8),
                (74, 98, -56, 5.13),
                (87, 89, -32 + 7 * a, 6.4),
                (93 + 2 * b, 74 - 4 * f, -10 + 5 * a, 5.72),
                (95 + 1.13 * b, 62 + 9 * f, 3, 4.48),
                (93 + 2.54 * b, 58 + 11 * f, 13 + 4 * a, 3.29),
                (92.61 + 1.4 * b, 55 + 12 * f, 24 + 2 * a, 1.98),
                (91 + 1.67 * b, 53 + 12 * f, 31 + 3 * a, 1.02),
                (90 + 2.3 * b, 53 + 12 * f, 39 + 5 * a, 0.05),
            ]
            temple.lock(
                [(s * x, d, z, r * (0.71 + 0.223 * a)) for x, d, z, r in locks],
                0.768,
                (s * 0.618, 0.661, -0.32),
                0.413 + 0.191 * b,
                0.28 * a,
                fine=1.98,
                fuzz=0.618,
            )
        # Slender curls turn forward below the earlobe and break up
        # the line where the undercoat crosses the nape.
        for j in range(7):
            a = sin(2.673 * j + 0.47 * s)
            b = cos(4.692 * j)
            f = j / 6
            locks = [
                (107, -53, -47, 4.13),
                (126, -57, 7, 8.34),
                (139 + 9 * b, -47 + 8 * a, 42, 11.23),
                (138 + 9 * b, -28, 72 + 9 * a, 9.45),
                (124 + 7 * b, -4, 88 + 9 * f, 7.34),
                (111 + 5 * b, 18 + 4 * a, 94 + 9 * f, 4.1),
                (101 + 6 * b, 30 + 6 * a, 95 + 14 * f, 2.3),
                (92 + 4 * b, 45 + 11 * a, 87 + 16 * f, 0.12),
            ]
            temple.lock(
                [(s * x, d, z, r * (0.687 + 0.24 * a)) for x, d, z, r in locks],
                0.608,
                (s * 0.92, 0.346, 0.14),
                0.344 + 0.149 * a,
                0.318 * b,
                fine=1.54,
                fuzz=0.689,
            )
    # Lay the upper side waves over the join with the back. Their tips
    # rotate into the undercut behind each ear. Leave the lobes clear.
    for s in (-1.0, 1.0):
        for j in range(9):
            u = j / 8.0
            k = sin(j * 3.62 - 0.51 * s)
            v = cos(j * 2.37 + s * 0.92)
            d = -51.6 + u * 62 + 4.1 * k
            width = 0.838 + 0.16 * v
            keys = [
                (47.0, d + 8.0, -160.0, 3.22),
                (76.0 + 2.0 * k, d + 7.0, -161.0 + 5.0 * v, 7.17),
                (107.0 + 2.0 * k, d + 6.0, -134.0 + 4.7 * v, 9.11),
                (128.3 + 2.0 * v, d + 1.0, -106.0 + 2.0 * v, 10.82),
                (140.7 + 1.8 * v, d - 7.0, -77.0 + 4.1 * k, 10.36),
                (150.5 + 1.76 * v, d - 16.0, -52.0 + 3.8 * k, 9.27),
                (154.2 + 2.13 * v, d - 29.0, -24.0 + 4.0 * k, 7.91),
                (155.8 + 1.5 * v, d - 41.0, 9.0 + 7.0 * k, 6.146),
                (151.0 + 4.6 * v, d - 43.0 + 3.0 * k, 48.0 + 9.0 * k, 4.38),
                (134.0 + 4.1 * v, d - 33.0, 76.0 + 13.0 * k, 2.16),
                (104.0 + 4.1 * v, d - 18.0, 96.0 + 7.0 * k, 0.095),
            ]
            temple.lock(
                [(s * x, y, z, w * width) for x, y, z, w in keys],
                0.541,
                [(s * 0.53, 0.11, -0.872), (s, 0.22, -0.1), (s, 0.06, 0.238), (s * 0.81, 0.06, 0.49)],
                0.338 + 0.15 * k,
                0.31 * v,
                fine=1.741,
                fuzz=0.731,
            )
    temple.finish()
    # Light catches a thinner outer layer before reaching the undercoat.
    for sign in (-1, 1):
        for j in range(5):
            off = 5.41 * j
            keys = [
                (-22, 55 - off, -169, 11),
                (sign * (19 + off * 0.22), 36 - off, -192 - j * 0.45, 16),
                (sign * (64 + off * 0.74), 41 - off, -185 + off * 0.62, 16),
                (sign * (107 + off), 56 - off, -130 + off, 13),
                (sign * (146 + off * 0.41), 39 - off, -65 + off, 11),
                (sign * (161 + off * 0.45), 16 - off, -21 + off, 8),
                (sign * (173 + off * 0.43), -6 - off, 11 + off, 6),
                (sign * (167 + off * 0.42), 9 - off, 61 + off, 4),
                (sign * (121 + off), 21 - off, 102 + off, 0.12),
            ]
            L(
                keys,
                0.76,
                [(0, 0, -1), (sign, 0.1, -0.46), (sign, 0, 0.13), (0.27 * sign, 0, 1)],
                0.26 + j * 0.075,
                0.46,
                fine=1.7,
            )
        for j in range(3):
            L(
                [
                    (sign * 60, 109, -90, 3),
                    (sign * 78, 82, -51, 5),
                    (sign * 90, 61, -18, 4.9 - j),
                    (sign * (92 + j * 1.1), 53 - j * 3, 1 + j, 2.1),
                    (sign * 93, 47 - j * 2, 24 + j * 4, 0.05),
                ],
                0.4,
                (sign * 0.78, 1, 0),
                0.51,
                fine=2.21,
                fuzz=0.62,
            )
        for j in range(3):
            b = j * 6.0
            L(
                [
                    (sign * 123, 2.0, -45, 3),
                    (sign * 140, -5, 9, 11 - j),
                    (sign * (144 + b), -2, 48 + b, 13 - j),
                    (sign * (130 + b), 12, 77 + b, 12 - j),
                    (sign * (97 + b), 29, 90 + b, 6 - j),
                    (sign * (79 + b), 43, 85 + b, 0.1),
                ],
                0.57,
                (sign * 0.58, 1, -0.03),
                0.43 + j * 0.083,
                fine=1.41,
            )
        for j in range(4):
            dx = 9 * j
            L(
                [
                    (-23, 59 - dx, -159, 6),
                    (-19 + sign * 11, 54 - dx, -188, 12),
                    (sign * 19 - 19, 53 - dx, -196, 12 - j),
                    (sign * 67 - 6, 59 - dx, -181, 13),
                    (sign * 97, 52 - dx, -148, 8),
                    (sign * 127, 43 - dx, -86, 0.085),
                ],
                0.81,
                [(0.0, 0.0, -1.0), (sign, 0.25, -0.25)],
                0.41,
                fine=1.31,
            )
    for j in range(16):
        a = 1.657 + 0.198 * j
        off = sin(5.342 * j)

        def P(r, d, z, sw, w):
            return [r * sin(a + sw), d * cos(a + sw) - 16, z, w]

        q = [
            (-15, 19.0, -171, 7),
            P(23, 53, -197, -0.134, 13),
            P(73, 94, -176, 0.02, 19),
            P(121, 148, -113, 0.135, 18),
            P(159, 169, -49 + off * 22, 0.075, 13),
            P(175, 185, 28 + off * 19, -0.184 * off, 14),
            P(155, 175, 84 + 17 * off, -0.192 * off, 11),
            P(127, 140, 118 + off * 10, -0.093 * off, 7),
            P(68, 79, 142, 0.074, 0.13),
        ]
        L(
            q,
            0.56,
            [(0, 0, -1), (sin(a), cos(a), -0.28), (sin(a), cos(a), 0.32)],
            0.41 + off * 0.171,
            off,
            fine=1.35,
        )


def pony(g):
    h = g.h
    g.cap(
        [
            (0, -123),
            (14, -123),
            (29, -112),
            (43, -99),
            (53, -78),
            (66, -18),
            (77, -7),
            (91, -6),
            (106, 41),
            (131, 67),
            (154, 73),
            (180, 80),
        ],
        4,
    )
    L = g.lock
    # Draw all five elevations of swept hair into one tie, then break the
    # regularity at the temple and around the elastic.
    for s in [-1, 1]:

        def sweep(points, n=(1, 0.09, -0.25), deep=0.58, tone=0.4, **kw):
            a = np.asarray(n) * [s, 1, 1]
            L([(s * x, d, v, w) for x, d, v, w in points], deep, a, tone, **kw)

        for k in range(5):
            t = k / 4
            sweep(
                [
                    (31 + 32 * t, -56, 55 - 91 * t, 13),
                    (32 + 57 * t, -98, 57 - 89 * t, 25),
                    (31 + 56 * t, -137, 28 - 81 * t, 25),
                    (12 + 29 * t, -157, -9 - 27 * t, 21),
                    (7, -174, -73, 9),
                ],
                (0.54, -0.77, 0.28),
                0.67,
                0.158,
            )
        for j in range(5):
            off = sin(j * 3.76 + s)
            x = j * 19
            sweep(
                [
                    (9 + x * 0.48, 84, -112 + 6 * j, 9),
                    (9 + x * 0.6, 94, -137 + j * 9, 17),
                    (12 + x * 0.867, 52, -172 + j * 11, 26),
                    (13 + x, -11, -177 + j * 16, 32),
                    (15 + x, -78, -161 + j * 17, 27),
                    (12 + x * 0.647, -132, -132 + j * 12, 22),
                    (2 + x * 0.26, -162, -76, 8),
                ],
                [(0.1, 0.71, -0.74), (0.19 + j * 0.16, -0.11, -0.85), (0.21, -0.91, -0.21)],
                0.69,
                0.23 + 0.076 * off,
            )
        for j in range(4):
            shift = j * 12.0
            sweep(
                [
                    (72 + 4 * j, 38, -77 + shift, 14),
                    (90 + 3 * j, 16, -69 + shift, 26),
                    (95 + 5 * j, -31, -61 + shift, 34),
                    (92 + 2 * j, -83, -72 + shift, 34),
                    (62 + 3 * j, -132, -79 + shift, 30),
                    (4 + j * 6, -155, -65, 12),
                ],
                (0.87, -0.22, -0.1),
                0.64,
                0.226,
            )
        for j in range(5):
            x = 23.0 + j * 13
            sweep(
                [
                    (s * 3 + j * 7, 84, -108 - 2 * j, 9),
                    (x * 0.71, 116, -124 + 3 * j, 20),
                    (x, 90, -149 + j * 12, 25),
                    (x + 12, 46, -175 + 14 * j + 4 * s, 27),
                    (x + 21, -22, -183 + j * 13 + 1 * s, 25),
                    (x + 13, -88, -161 + 12 * j, 24),
                    (x * 0.74, -141, -121 + 5 * j, 21),
                    (x * 0.33, -171, -82, 7),
                ],
                [(0.26, 0.63, -0.89), (0.52 + 0.1 * j, -0.22, -0.84), (0.42, -0.91, -0.23)],
                0.64,
                0.32 + 0.097 * j,
                spiral=0.16 * j,
            )
        sweep(
            [
                (88, 4, -23, 16),
                (91, -33, 11, 17),
                (79, -82, 35, 18),
                (61, -127, 21, 21),
                (39, -155, -17, 17),
                (13, -169, -75, 6),
            ],
            [(0.91, -0.13, 0.22), (0.73, -0.57, 0.44), (0.49, -0.93, 0.28)],
            0.617,
            0.48,
        )
        sweep(
            [
                (68, -22, 18, 10),
                (72, -46, 45, 17),
                (54, -84, 52, 20),
                (43, -126, 37, 17),
                (30, -149, -24, 17),
                (18, -162, -67, 4),
            ],
            [(0.63, -0.5, 0.44), (0.54, -0.88, 0.26)],
            0.57,
            0.36,
        )
        for j in range(4):
            shift = j * 19.0
            offset = 3 * s
            sweep(
                [
                    (83 - j * 9, 76 + 8 * j, -27 - shift, 7),
                    (94 - j * 5, 51 + 9 * j, -14 - shift * 0.85, 16),
                    (108, 11 + j * 12, -13 - shift, 21),
                    (111 + 5 * sin(s + j), -29 + 4 * j, -13 - shift * 1.08, 22),
                    (97 + j * 2, -81, -36 - shift * 1.02 + offset, 24),
                    (75 - j, -122, -54 - shift * 0.89, 20),
                    (40, -155, -68 - shift * 0.61, 15),
                    (19, -175, -76, 4),
                ],
                [(0.8, 0.59, -0.2), (1, 0, -0.22), (0.54, -0.79, -0.26)],
                0.66,
                0.38 + 0.14 * sin(4 * j + s),
                spiral=0.43 * s,
            )
            sweep(
                [
                    (79 - j * 9, 73 + 9 * j, -21 - shift, 9),
                    (96 - j * 5, 47 + j * 13, -8 - shift * 0.88, 18),
                    (114, 10 + j * 9, -3 - shift + offset, 18),
                    (119 + 4 * sin(s + j), -29 + 4 * j, -8 - shift * 1.14, 19),
                    (109, -77, -32 - shift * 1.16 + offset, 15),
                    (73, -136, -61 - shift * 0.83, 12),
                    (42, -158, -70 - shift * 0.61, 6),
                    (21, -173, -77, 1),
                ],
                [(0.79, 0.6, -0.14), (0.9, -0.21, -0.16), (0.56, -0.77, -0.21)],
                0.58,
                0.54 + 0.117 * sin(j * 6.742),
                spiral=-0.38 * s,
                fine=1.49,
            )
        sweep(
            [
                (0, 85, -116, 9),
                (21, 106, -143, 16),
                (59, 111, -144, 23),
                (92, 81, -125, 26),
                (114, 33, -104, 25),
                (113, -11, -109, 23),
                (96, -74, -120, 22),
                (69, -117, -119, 12),
                (16, -174, -74, 2),
            ],
            [(0.31, 0.86, -0.49), (0.87, 0.36, -0.34), (0.91, -0.52, -0.41)],
            0.776,
            0.41,
        )
        sweep(
            [
                (13, 104, -121, 8),
                (39, 130, -131, 14),
                (64, 127, -126, 18),
                (95, 93, -95, 22),
                (115, 49, -62, 23),
                (124, 20, -53, 19),
                (131, -15, -57, 16),
                (114, -82, -92, 12),
                (57, -135, -99, 0.23),
            ],
            [(0.56, 0.8, -0.43), (0.87, 0.5, -0.29), (0.91, -0.52, -0.33)],
            0.718,
            0.45,
        )
        sweep(
            [
                (49, 103, -106, 5),
                (71, 113, -88, 15),
                (89, 93, -62, 16),
                (105, 65, -38, 15),
                (118, 30, -30, 12),
                (131, -14, -37, 11),
                (134, -36, -48, 6),
                (122, -62, -78, 0.14),
            ],
            (0.91, 0.58, -0.22),
            0.61,
            0.53,
        )
        sweep(
            [(75, 68, -61, 12), (89, 57, -25, 10), (90, 45, 13, 5.6), (94, 39, 30, 0.21)],
            (0.58, 0.75, 0.1),
            0.311,
            0.26,
        )
        for j in range(5):
            sweep(
                [
                    (38 - j * 5, 112, -118, 4),
                    (78 - j * 5, 91, -91, 5),
                    (88 - j * 2, 75, -51, 4),
                    (88 + j, 58, -18, 3),
                    (93 + j, 43, 8 + j, 0.91),
                    (94 + j, 39, 20 + j, 0.12),
                ],
                (0.58, 0.77, 0),
                0.43,
                0.52,
            )
        # Break up the straight line along the temple. The thin ribbons
        # cross the side light at different elevations before curling up.
        for j in range(6):
            y = j * 5.34
            sweep(
                [
                    (67 - j * 4, 83, -61 - y, 3.54),
                    (68 - j * 4, 107, -79 - y, 8.15),
                    (82 - j * 2, 96, -54 - y, 9.47 - j * 0.51),
                    (108 + j, 82, -26 - y, 8.36),
                    (124 + j * 1.36, 49, -12 - y, 9.513),
                    (130 + j * 1.54, 7, -17 - y, 7.65),
                    (127 + j * 0.67, -13, -40 - y, 4.1),
                    (116, -49, -63 - y, 0.17),
                ],
                [(0.58, 0.79, -0.38), (0.89, 0.29, -0.14), (0.77, -0.39, -0.16)],
                0.463,
                0.38 + 0.044 * j,
                fine=1.74,
                fuzz=1.26,
            )
        for j in [0, 1, 2]:
            y = j * 9.34
            sweep(
                [
                    (71, 61, -81, 4.3),
                    (80, 94, -53 - y, 5.12),
                    (82, 91, -27 - y, 4.2),
                    (94, 77, -11 - y, 2.54),
                    (112, 56, -7 - y, 0.912),
                    (121, 35, -13 - y, 0.07),
                ],
                (0.5, 0.71, -0.19),
                0.43,
                0.412 + 0.088 * j,
                fine=1.89,
                fuzz=1.34,
            )
        # The loose strands in front of the ears have their own swing group.
        if s < 0:
            # A slim escape curls behind the stud, clearing the cheek.
            wig = Groom(h, 6471, "Tendril near")
            for j in range(3):
                r = sin(2.38 * j)
                wig.lock(
                    [
                        (-89, 61, -41, 2.76),
                        (-108, 20, -17, 2.17),
                        (-124, -1, 28, 1.81),
                        (-111 - 2 * j, -13, 40, 1.071),
                        (-108 + 4.3 * r, -15, 57, 0.67),
                        (-104 + 4.93 * r, -21, 72, 0.431),
                        (-97 + 4 * r, -17, 84, 0.063),
                    ],
                    0.691,
                    (-0.586, 0.861, -0.283),
                    0.59 + 0.068 * r,
                    fine=1.916,
                    fuzz=0.577,
                )
            wig.finish()
            # The ear facing the lens is tucked, exposing the gold drop.
            for j in range(3):
                sweep(
                    [
                        (76, 69, -44, 4),
                        (83, 62, -19, 3.27),
                        (84 + j, 58, 4 + j, 2.11),
                        (86 + j, 47, 19 + 1.2 * j, 1.38),
                        (90 + j, 43, 29 + j, 0.149),
                    ],
                    (0.68, 0.584, 0.1),
                    0.52,
                    0.495 + j * 0.064,
                )
            continue
        wig = Groom(h, 831 + s, "Tendril " + ("left" if s > 0 else "right"))
        for j in range(5):
            width = [4.0, 2.31, 1.12, 0.77, 0.54][j]
            k = 2.6 * j
            keys = [
                (81, 71, -63, 3),
                (99, 69, -19, 1.21 * width),
                (98 + s * 4, 68, 17 + k, width),
                (114 + s * 8 + k, 59 + 3 * j, 58, 0.78 * width),
                (117 + s * 4 + k, 66, 92 - s * 6, 0.64 * width),
                (92 + s * 5, 77 - k, 116, 0.49 * width),
                (85 + s * 4 - j, 74, 136 + 5 * s, 0.3 * width),
                (96 + s * 10, 72, 181 + 5 * s - 2 * j, 0.06),
            ]
            wig.lock(
                [(s * x, 1.06 * d, z, r * (0.584 if s == 1 else 0.393)) for x, d, z, r in keys],
                0.69,
                (s * 0.33, 1, -0.03),
                0.51,
                fine=1.73,
                fuzz=0.635,
            )
        wig.finish()
    L(
        [
            (-3, 94, -109, 8),
            (-14, 135, -143, 20),
            (-38, 128, -159, 22),
            (-74, 106, -143, 25),
            (-103, 73, -101, 18),
            (-115, 25, -82, 13),
            (-112, -32, -74, 0.17),
        ],
        0.663,
        (-0.49, 1, -0.5),
        0.39,
    )
    L(
        [
            (-10, 94, -112, 6),
            (-33, 130, -136, 17),
            (-60, 132, -114, 19),
            (-73, 122, -91, 17),
            (-88, 101, -63, 14),
            (-108, 81, -40, 9),
            (-129, 47, -39, 0.1),
        ],
        0.49,
        (-0.57, 0.8, -0.19),
        0.46,
    )
    L(
        [
            (-9, 98, -117, 5),
            (3, 115, -159, 19),
            (41, 109, -172, 28),
            (75, 77, -164, 26),
            (108, 34, -143, 20),
            (118, -34, -117, 17),
            (86, -99, -119, 0.13),
        ],
        0.61,
        [(0, 0.71, -0.64), (0.88, 0.26, -0.47)],
        0.54,
    )
    L(
        [
            (-11, 91, -114, 8),
            (11, 122, -150, 23),
            (41, 129, -143, 22),
            (75, 127, -101, 25),
            (102, 98, -62, 22),
            (119, 68, -46, 14),
            (129, 34, -41, 8),
            (129, 18, -38, 0.13),
        ],
        0.61,
        (0.39, 0.87, -0.27),
        0.46,
    )
    L(
        [
            (-8, 92, -108, 4),
            (8, 133, -139, 16),
            (25, 149, -113, 16),
            (41, 150, -72, 13),
            (57, 136, -49, 10),
            (80, 117, -32, 6),
            (101, 95, -24, 0.14),
        ],
        0.57,
        (0.19, 1, -0.12),
        0.52,
    )
    for k in (-1, 1):
        for j in range(5):
            t = j * 4.14
            L(
                [
                    (k * 7, 99, -112, 5),
                    (k * (29 + t), 127, -119 + t, 9),
                    (k * (46 + t), 117, -109 + t, 8.44),
                    (k * (65 + t), 96, -74 + t, 6.76),
                    (k * (75 + t), 80, -46 + t, 4.33),
                    (k * (91 + t), 62, -29 + t, 0.096),
                ],
                0.58,
                (k * 0.46, 0.83, -0.26),
                0.37 + 0.07 * j,
                fine=1.8,
            )
    # Roots sweep away from the forehead in overlapping rolls.
    # Ends tuck into the gathering at the back of the skull.
    for s in (-1, 1):
        for j in range(6):
            v = j * 8.35
            L(
                [
                    (s * 5, 107, -118, 3.94),
                    (s * (19 + v * 0.721), 135, -147 + 0.49 * v, 9.47),
                    (s * (48 + v * 0.86), 117, -173 + 0.94 * v, 13.76),
                    (s * (72 + v * 0.82), 88, -164 + 1.63 * v, 11.92),
                    (s * (83 + v * 0.95), 34, -146 + 1.75 * v, 8.83),
                    (s * (91 + v * 0.672), -18, -137 + 1.74 * v, 8.11),
                    (s * (54 + v), -93, -123 + 0.959 * v, 4.07),
                    (s * (14 + v * 0.36), -168, -81, 0.167),
                ],
                0.632,
                [
                    (s * 0.16, 0.64, -0.73),
                    (s * 0.66, 0.39, -0.45),
                    (s * 0.81, -0.16, -0.32),
                    (s * 0.53, -0.7, -0.29),
                ],
                0.312 + 0.047 * j,
                0.14 * s,
                fine=1.247,
            )
    face = Groom(h, 2349, "Face framing")
    for j in [0, 1, 2]:
        u = j * 2.67
        face.lock(
            [
                (-6 + u, 96, -111, 3),
                (-3 + u, 131, -116, 6),
                (-1 + u, 143, -97, 4.5),
                (7 + u * 1.33, 148, -64, 2.69),
                (17 + u * 1.68, 144, -40, 1.385),
                (29 + u * 2.385, 135, -26, 0.096),
            ],
            0.56,
            (0.11, 1, -0.1),
            0.43 + j * 0.071,
            fine=2,
        )
        face.lock(
            [
                (-4 + u, 96, -111, 4),
                (6 + u, 127, -125, 9),
                (16 + u, 148, -93, 7),
                (28 + u, 156, -57, 3.01),
                (42 + u * 1.34, 145, -38, 1.82),
                (64 + u * 1.421, 135, -28, 0.1),
            ],
            0.41,
            (0.11, 1, -0.1),
            0.55 - j * 0.07,
            fine=2.0,
        )
    for j in range(4):
        v = 2.31 * j
        face.lock(
            [
                (-13 + v, 111, -125, 1.2),
                (-7 + v, 135, -128, 3.96),
                (2 + v, 144, -98, 2.22),
                (11 + v * 0.84, 148, -66, 2.11),
                (16 + v, 151, -45, 1.52),
                (23 + v, 146, -31, 0.98),
                (37 + v * 1.46, 134, -22 + 1.21 * j, 0.081),
            ],
            0.511,
            (0.37, 1.0, 0.36),
            0.42 + 0.094 * j,
            fine=2.23,
            fuzz=0.592,
        )
    face.finish()
    L(
        [
            (-5, 96, -111, 4),
            (8, 121, -168, 17),
            (17, 71, -193, 24),
            (27, 6, -189, 25),
            (46, -51, -178, 20),
            (56, -103, -145, 10),
            (41, -131, -115, 0.35),
        ],
        0.51,
        (0.25, 0.12, -1),
        0.61,
    )
    for j in range(7):
        x = j * 4
        L(
            [
                (x - 13, 96, -121, 5),
                (x - 4, 129, -142, 9),
                (x + 13, 151, -123, 8),
                (x + 32, 153, -83, 5.12),
                (x + 52, 147, -69, 4.41),
                (x + 69, 132, -51, 2.9 - j * 0.27),
                (x + 89, 111, -44 + j, 0.12),
            ],
            0.552,
            (0, 1, -0.32),
            0.34 + 0.07 * j,
            fuzz=1.34,
        )
    for j in range(4):
        z = j * 7
        L(
            [
                (-26, 82, -127, 6),
                (-42, 81, -164, 16),
                (-26, 45, -185, 19),
                (19 + z, 14 - z, -190 + z * 0.31, 19),
                (52 + z, -20 - z, -174 + z * 0.32, 14),
                (95, -75 - z, -146 + z * 0.41, 8),
                (97, -101, -123 + z * 0.4, 0.09),
            ],
            0.58,
            [(0, 0.41, -0.9), (0.41, -0.17, -1)],
            0.51,
        )
    for s in (-1, 1):
        for j in range(3):
            k = j * 12.0
            L(
                [
                    (s * 67, 73, -96 - k, 4),
                    (s * 87, 64, -69 - k, 11),
                    (s * (104 + j * 4), 28, -45 - k, 14),
                    (s * (115 + j * 3), -27, -43 - k, 14),
                    (s * (112 + j * 2), -84, -76 - k, 12),
                    (s * 89, -120, -101 - k, 7),
                    (s * 59, -133, -111 - k, 0.14),
                ],
                0.64,
                (s, 0.3, -0.47),
                0.56,
                fine=1.42,
            )
    for s in [-1, 1]:
        for j in range(4):
            y = 6.3 * j
            L(
                [
                    (s * 93, -15, 3, 5),
                    (s * 91, -31, 26 + y, 10),
                    (s * 77, -43, 51 + y, 14),
                    (s * 61, -76, 59 + y * 0.6, 14),
                    (s * 42, -126, 32 + y * 0.4, 15),
                    (s * 19, -164, -11 + y * 0.25, 13),
                    (s * 8, -165, -66, 3),
                ],
                0.736,
                (s * 0.794, -0.651, 0.315),
                0.36 + 0.04 * j,
            )
        for j in [0, 1, 2]:
            o = 6 * j
            L(
                [
                    (s * 17, -163, -68, 5),
                    (s * (27 + o), -183, -61, 12),
                    (s * (24 + o), -189, -91, 14),
                    (s * 13, -187, -113 - o, 11),
                    (0, -163, -109 - o, 4),
                ],
                0.67,
                (s * 0.81, -0.53, -0.18),
                0.38 + 0.091 * j,
            )
    for side in [-1, 1]:
        for i in range(5):
            v = i * 2.43
            L(
                [
                    (side * (40 + v), 119, -92 - v, 2.41),
                    (side * (58 + v * 0.6), 113, -88 - v, 3.91),
                    (side * (64 + v), 100, -63 - v, 2.96),
                    (side * (71 + v), 90, -40 - v, 1.69),
                    (side * (81 + v * 0.67), 69, -16 - v, 0.118),
                ],
                0.47,
                (side * 0.6, 0.736, -0.27),
                0.381 + i * 0.04,
                fine=2.17,
            )
    # Soft, broken silhouette where the swept-up sides cross the ear.
    for sign in (-1.0, 1.0):
        for i in range(6):
            fx = sin(4.71 * i)
            sy = cos(i * 2.3)
            k = i / 5.0
            L(
                [
                    (sign * x, d, z, r)
                    for x, d, z, r in [
                        (48 + 7 * k, 79, -108 + 5 * k, 3.0),
                        (76 + 6 * fx, 95, -87 + 6 * sy, 4.6),
                        (94 + 6 * fx, 87, -56 + 11 * sy, 6.87 - 2.6 * k),
                        (109 + 6 * fx, 58, -34 + 9 * sy + 6 * k, 6.28),
                        (119 + 3 * fx, 22, -31 + 9 * sy + 7 * k, 5.62 - 1.08 * k),
                        (117 + 3 * fx, -11, -32 + 7 * sy, 4.82),
                        (111, -54, -62 + 20 * sy, 3.04),
                        (79, -87, -95 + 11 * sy, 0.16),
                    ]
                ],
                0.633,
                (sign * 0.617, 0.72, -0.12),
                0.416 + 0.269 * k,
                0.792 + fx,
                fine=1.62,
                fuzz=1.22,
            )
    for j in range(6):
        k = sin(j * 4.67)
        v = 4.23 * j
        L(
            [
                (-9 + v * 0.21, 89, -132, 3.17),
                (-35 - v * 0.64, 105, -145 - v * 0.44, 7.1 + k * 0.961),
                (-57 - v, 96, -129 + v * 0.71, 9.6 + k * 1.08),
                (-77 - 0.83 * v, 92, -91 + 0.87 * v, 8.21),
                (-97 - v * 0.82, 89, -62 + 0.71 * v, 8.92),
                (-116 - 0.81 * v, 62, -49 + 0.65 * v, 7.87),
                (-128 - 0.77 * v, 27, -52 + 0.42 * v, 6.89),
                (-119 - 0.61 * v, -22, -66 + 1.12 * v, 5.1),
                (-98, -81, -92 + v * 0.42, 3.78),
                (-53, -137, -102 + v * 0.31, 0.17),
            ],
            0.576,
            [(0, 0.92, -0.48), (-0.82, 0.63, -0.17), (-0.81, 0.39, -0.19), (-0.71, -0.71, -0.12)],
            0.471 + 0.153 * k,
            0.347 * k,
            fine=1.55,
            fuzz=1.08,
        )
    # The near side has a curl that turns in front of the ear, then
    # floats back towards the neck. The earring remains behind it.
    tendril = Groom(h, 2735, "Tendril cheek")
    for j in range(5):
        a = sin(4.11 * j)
        b = cos(3.43 * j)
        u = j / 4.0
        p = [
            (-63, 51, -79, 1.74),
            (-83, 72, -54, 3.16),
            (-93, 79, -31.0, 3.44),
            (-96, 72, -5, 3.03),
            (-97, 65, 16, 2.51),
            (-95, 69, 35 + 5 * b, 1.77),
            (-92, 78, 52 + 5 * b, 1.48),
            (-92, 78, 71 + 5 * b, 1.084),
            (-95, 73, 86 + 5 * b, 1.09),
            (-99, 61, 103 + 6 * b, 0.871),
            (-100, 55, 116 + 6 * b, 0.611),
            (-95, 59, 128 + 7 * b, 0.383),
            (-97, 62, 139 + 9 * b, 0.058),
        ]
        tendril.lock(
            [(x + 1.21 * a, d + 1.41 * b, z + 3 * u, r * (0.771 + 0.311 * a)) for x, d, z, r in p],
            0.638,
            (-0.801, 0.433, -0.32),
            0.42 + 0.153 * a,
            0.39 * b,
            fine=2.21,
            fuzz=0.397,
        )
    tendril.finish()
    unbound = Groom(h, 5023, "Loose part")
    for j in range(11):
        u = j / 10.0
        a = sin(3.543 * j)
        b = cos(4.32 * j)
        p = [
            (-27, 69, -147, 1.93),
            (-2, 109, -152 - 10 * u, 5.11),
            (12 + 9 * u, 136, -132 - 17 * u, 7.31),
            (17 + 18 * u, 154, -98 - 14 * u, 6.85),
            (20 + 30 * u, 150 - 4.7 * u, -67 - 14 * u, 3.124),
            (26 + 37 * u, 145, -48 - 16 * u, 2.31),
            (39 + 40 * u, 138, -37 - 16 * u, 1.72),
            (58 + 36 * u, 127, -21 - 19 * u, 0.884),
            (74 + 37 * u, 111, -12 - 15 * u, 0.09),
        ]
        unbound.lock(
            [(x + 1.34 * b, d + 2.9 * a, z - 3.93 * b, r * (0.558 + 0.25 * a)) for x, d, z, r in p],
            0.54,
            (0.31, 0.861, -0.36),
            0.518 + 0.133 * b,
            0.344 * a,
            fine=2.83,
            fuzz=0.623,
        )
    for j in range(10):
        u = j / 9.0
        a = sin(1.54 * j)
        b = cos(4.117 * j)
        p = [
            (-16, 84, -149, 2.0),
            (-56 - 6 * u, 117, -132 + 15 * u, 4.51),
            (-88 - 9 * u, 106, -99 + 27 * u, 7.12),
            (-103 - 8 * u, 87, -56 + 16 * u, 7.711),
            (-121 - 8 * u, 51, -37 + 11 * u, 6.84),
            (-126 - 3 * u, 11, -33 + 21 * u, 5.33),
            (-111 + 3 * u, -29, -39 + 16 * u, 3.42),
            (-96, -71, -51 + 11 * u, 2.14),
            (-72, -106, -59 + 6 * u, 1.41),
            (-42, -151, -77, 0.16),
        ]
        unbound.lock(
            [(x + 2.41 * b, d + 4.61 * a, z - 3.43 * b, r * (0.718 + 0.259 * a)) for x, d, z, r in p],
            0.64,
            [(-0.236, 0.692, -0.71), (-0.867, 0.374, -0.323), (-0.861, -0.276, -0.09)],
            0.418 + 0.177 * a,
            0.415 * b,
            fine=2.32,
            fuzz=0.889,
        )
    # A tapered, broken forelock skips across the inside of the arch.
    for k in range(3):
        curve = [
            (-16, 77, -143, 1.84),
            (-4, 114, -151, 3.54),
            (7, 138, -133, 3.71),
            (10, 144, -98, 3.29),
            (14, 147, -69, 2.81),
            (21, 147, -49, 2.06),
            (31, 146, -36, 1.41),
            (45, 139, -26, 0.76),
            (62, 126, -23, 0.054),
        ]
        unbound.lock(
            [
                (
                    x + (k - 1) * (0.5 + j * 0.52),
                    d + 1.94 * sin(k * 4.51),
                    z - 3.21 * k,
                    r * (1.11 if not k else 0.39),
                )
                for j, (x, d, z, r) in enumerate(curve)
            ],
            0.47,
            (0.413, 0.945, -0.27),
            0.64 - 0.11 * k,
            0.24,
            fine=2.76,
            fuzz=0.474,
        )
    # Scalloped ribbons lead the eye from each temple to the tie.
    # Each fan lifts off the skull at a different depth and then tucks
    # into the elastic. These run with the side waves during the head turn.
    for sign in (-1.0, 1.0):
        for j in range(12):
            level = j // 4
            f = (j % 4) / 3.0
            phase = sin(2.457 * j + 0.462 * sign)
            level += 0.408 * f
            margin = 3.1 * phase
            t = level
            path = [
                (34.0 + 12 * t, 32.0, -117.0 + 36.0 * t, 1.51),
                (73.0 + 9 * t, 56.0 - 2.0 * t, -147.0 + 39.0 * t, 5.11),
                (98.0 + 7.2 * t, 61.0 - 4.0 * t, -138.0 + 40.0 * t, 8.62),
                (113.0 + 6.6 * t, 47.0 - 5.0 * t, -121.0 + 40.0 * t, 10.51),
                (123.0 + 1.83 * t, 15.0 - 8 * t, -111.0 + 36.1 * t, 10.93),
                (115.0 + 2.7 * t, -35.0 - 7.1 * t, -114.0 + 34.3 * t, 10.33),
                (102.0 + 1.86 * t, -88.0 - 4.0 * t, -124.0 + 30.6 * t, 8.84),
                (77.0 + 2.13 * t, -127.0 + 1.6 * t, -124.0 + 23.9 * t, 6.16),
                (42.0 + 1.94 * t, -149.0, -109.0 + 17.0 * t, 3.7),
                (15.0 + 1.16 * t, -172.0, -83.0 + 6.0 * t, 0.13),
            ]
            locks = [
                (
                    sign * (x + 2.4 * phase),
                    d + 3.0 * phase,
                    z + margin - 2.0 * f,
                    r * (0.77 + 0.186 * phase),
                )
                for x, d, z, r in path
            ]
            unbound.lock(
                locks,
                0.611,
                [
                    (sign * 0.34, 0.91, -0.53),
                    (sign * 0.941, 0.451, -0.336),
                    (sign * 0.95, -0.07, -0.284),
                    (sign * 0.36, -0.871, -0.231),
                ],
                0.39 + 0.132 * phase,
                0.487 * phase,
                fine=1.81,
                fuzz=0.79,
            )
    # Lead out of the part in a taper that thins towards the brow.
    for j in range(5):
        u = j / 4
        k = sin(4.534 * j)
        p = [
            (-17.4, 86, -126.0, 1.71),
            (-11.0, 124.0, -125.0 + 6.0 * k, 3.51),
            (-7.0 + 4.0 * u, 147.0, -106.0 + 6 * k, 4.31),
            (-3.0 + 7 * u, 158.0, -91.0 + 4 * k, 3.11),
            (1.0 + 11 * u, 159.0, -67.0 + 4.0 * k, 2.33),
            (10.0 + 12 * u, 154.0, -44.0 + 4.0 * k, 1.47),
            (19.0 + 18 * u, 147.0, -31.0 + 4.0 * k, 0.814),
            (31.0 + 21 * u, 138.0, -24.0 + 4.1 * k, 0.092),
        ]
        unbound.lock(
            p, 0.433, (0.081, 0.981, -0.231), 0.438 + 0.114 * k, 0.26 * k, fine=2.0, fuzz=0.781
        )
    unbound.finish()
    h.oval("Knot", (-4, -165, -76), (39, 38, 42), g.dark)
    fall(h)


def fall(h):
    """Tied waves. A short root arc rises from the elastic. Its cross
    section rolls from vertical to horizontal, then contracts at the curl.
    Keep the shorter outside ends independent of the long underlayer.
    """
    g = Groom(h, 744, "High pony")
    for layer, n, radius, width in [
        (0, 7, 27, 29.3),
        (1, 13, 61, 23.7),
        (2, 15, 75, 12.86),
        (3, 19, 87, 4.22),
    ]:
        for i in range(n):
            t = 2 * pi * i / n + 0.37 * layer
            c = cos(t)
            s = sin(t)
            a = sin(3.41 * i + 0.72 * layer)
            b = cos(2.57 * i - 0.47 * layer)
            r = radius * (1.0 + 0.087 * b)
            w = width * (1.0 + 0.118 * a)
            shift = 0.32 * b
            end = (0.0, 18.0, 29.0, 44.0)[layer]
            trim = end * (1.0 + a * 0.773)
            xs, ys = c * r, s * r
            pts = [
                (-6 + 0.079 * xs, -159.0, -73.0 + 0.11 * ys, w * 0.267),
                (-9 + 0.413 * xs, -184.0 + 0.13 * ys, -87.0 + 0.336 * ys, w * 0.582),
                (-12 + 0.667 * xs, -212.0 + 0.193 * ys, -99.0 + 0.535 * ys, w * 0.841),
                (-22 + 0.814 * xs, -239.0 + 0.565 * ys, -79.0 + 0.527 * ys + 8.0 * a, w * 0.968),
            ]

            def arc(x, d, z, scale, turn, thick, yr=1.0):
                # Keep the front waves descending as the twist changes sign.
                # A large common reversal can read as a tie across the tail.
                angle = t + 0.596 * turn + 0.116 * sin(t + z / 43.5)
                pts.append((x + scale * r * cos(angle), d + yr * scale * r * sin(angle), z, w * thick))

            arc(-44, -245, -35 + 7.73 * a, 0.96, 0.191 + shift * 0.41, 1.041, 0.824)
            arc(-63, -232, 10 + 10.14 * a, 1.142, 0.339 + shift * 0.68, 1.196, 0.841)
            arc(-71, -224, 52 + 11.36 * b, 1.139, 0.157 + shift * 0.51, 1.119, 0.828)
            arc(-52, -213, 99 + 14.12 * b, 1.034, -0.41 - shift * 0.51, 1.194, 0.97)
            arc(-45, -208, 139 + 14.1 * a - trim * 0.143, 1.094, -0.719 - shift, 1.108, 0.916)
            arc(-61, -215, 184 + 13.1 * a - trim * 0.321, 1.158, -0.481 - 0.55 * shift, 1.021, 0.89)
            arc(-72, -199, 221 + 13.8 * b - trim * 0.514, 1.001, 0.041 + 0.72 * shift, 0.913, 0.857)
            arc(-59, -183, 255 + 13.4 * b - trim * 0.746, 0.852, 0.616 + shift, 0.771, 0.733)
            arc(-34, -182, 284 + 11.47 * a - trim * 0.927, 0.742, 0.873 + shift, 0.593, 0.761)
            arc(-24, -199, 307 + 14.74 * a - trim, 0.71, 0.686 + shift, 0.441, 0.697)
            arc(-35, -224, 320 + 15.1 * a - trim, 0.719, 0.48 + 0.91 * shift, 0.279, 0.64)
            arc(-58, -237, 319 + 18.67 * a - trim, 0.721, 0.329 + 0.815 * shift, 0.131, 0.649)
            arc(-79 - 4.4 * b, -243, 303 + 21.61 * a - trim, 0.74, 0.21 + 0.51 * shift, 0.004, 0.644)
            g.lock(
                pts,
                0.793,
                [
                    (0, 0.42, -0.93),
                    (c, s, -0.21),
                    (cos(t - 0.42), sin(t - 0.42), 0.07),
                    (cos(t + 0.513), sin(t + 0.513), 0.12),
                ],
                0.302 + 0.133 * a + 0.092 * layer,
                0.873 * b,
                fine=(1.429 if layer < 2 else 1.997),
                fuzz=1.19 if layer < 3 else 1.63,
            )
    # Loose hair below the elastic. Preserve breathing room between these
    # smaller waves, including when they swing away from the neck.
    for j in range(12):
        u = j / 11.0
        a = cos(j * 5.137)
        b = sin(j * 3.43)
        w = 3.56 + 4.86 * (0.5 + 0.5 * a)
        paths = [
            (-8, -163, -74, 0.51),
            (-59, -193, -87 - 9 * a, 0.923),
            (-92 - 11 * u, -228, -67 + 7 * b, 1.18),
            (-105 - 13 * u, -235, -19, 1.163),
            (-119 - 14 * u, -206, 16 + 21 * b, 1.237),
            (-143 - 21 * u, -193, 51 + 12 * a, 1.329),
            (-149 - 23 * u, -206, 85 + 12 * a, 1.381),
            (-143 - 19 * u, -232, 118 + 9 * a, 1.172),
            (-136 - 14 * u, -245, 151 + 7 * b, 1.04),
            (-128 - 13 * u, -235, 177 + 11 * b, 0.91),
            (-139 - 18 * u, -224, 201 + 10 * a, 0.726),
            (-161 - 16 * u, -206, 215 + 11 * a, 0.494),
            (-181 - 15 * u, -193, 212 + 12 * a, 0.247),
            (-198 - 14 * u, -190, 196 + 14 * a, 0.01),
        ]
        g.lock(
            [
                (x + 5.6 * b, d + 29.3 * u + 4.6 * a, z + 31.0 * u * smooth((z + 11) / 150), w * r)
                for x, d, z, r in paths
            ],
            0.709,
            (-0.82, 0.473, -0.25),
            0.462 + 0.174 * b,
            0.684 * b,
            fine=1.836,
            fuzz=1.393,
        )
    for j in range(7):
        u = j / 6.0
        a = cos(5.183 * j)
        b = sin(4.121 * j)
        p = [
            (-5, -166, -74, 4.2),
            (-46, -201, -114, 7.3),
            (-86, -236, -94, 8.3),
            (-117, -261, -43, 8.4),
            (-136, -269, 23, 10.2),
            (-114, -257, 68, 8.6),
            (-99, -229, 99, 7.6),
            (-123, -217, 133, 6.41),
            (-163, -199, 164, 5.4),
            (-175, -179, 191, 4.72),
            (-171, -164, 215, 4.34),
            (-151, -148, 236, 3.62),
            (-128, -145, 242, 2.29),
            (-112, -154, 232, 0.067),
        ]
        g.lock(
            [
                (x - 12.1 * u, d + 11.19 * b, z + 11.31 * b + 8.5 * u, w * (0.556 + 0.414 * a))
                for x, d, z, w in p
            ],
            0.78,
            (-0.947, 0.242, -0.21),
            0.477 + 0.191 * a,
            0.614 * b,
            fine=2.11,
            fuzz=1.572,
        )
    # Three narrower, counter-curving locks frame the trailing edge.
    for group in range(3):
        for j in range(4):
            s = sin(4.319 * j + 1.21 * group)
            b = cos(2.611 * j - 1.79 * group)
            f = group / 2
            pts = [
                (-15, -154, -79, 3.17),
                (-42, -201, -110 - 12 * f, 5.71),
                (-76, -228, -117 - 9 * f, 7.69),
                (-110, -237, -88 - 20 * f, 9.53),
                (-131 - 13 * f, -227, -38 - 16 * f, 10.25),
                (-145 - 13 * f, -211, 6 - 9 * f, 9.31),
                (-135 - 29 * f, -191, 47 + 6 * f, 10.3),
                (-125 - 23 * f, -176, 87 + 15 * f, 9.43),
                (-153 - 18 * f, -173, 121 + 28 * f, 9.14),
                (-183 - 13 * f, -185, 144 + 34 * f, 8.77),
                (-191 - 11 * f, -196, 170 + 41 * f, 7.23),
                (-181 - 12 * f, -208, 193 + 43 * f, 5.73),
                (-153 - 16 * f, -226, 196 + 44 * f, 3.87),
                (-135 - 14 * f, -235, 178 + 47 * f, 0.13),
            ]
            g.lock(
                [
                    (
                        x + 5.29 * s,
                        d + 15.0 * f + 4.34 * b,
                        z + 8.72 * s + 3.4 * b,
                        r * (0.71 + 0.29 * b),
                    )
                    for x, d, z, r in pts
                ],
                0.585,
                (-0.94, 0.26, -0.35),
                0.543 + 0.189 * b,
                0.49 * s,
                fine=2.03,
                fuzz=1.11,
            )
    g.finish()


def crown(h):
    # The same family of silk-thin flyaways bridges intersecting long
    # waves at the part, with more density where light skims the temple.
    if not h.girl:
        return
    g = Groom(h, 8829, "Crown wisps")
    for side in (-1, 1):
        for ix in range(12):
            f = ix / 11
            k = sin(1.54 * ix + 1.19 * side)
            if h.bob:
                path = [
                    (-22, 53, -143, 2),
                    (-21 + side * 18, 79, -168 + f * 16, 3.0),
                    (-21 + side * 46, 107, -165 + f * 19, 4.31),
                    (side * 61, 131, -136 + f * 18, 5),
                    (side * (92 - 7 * f), 123, -88 + f * 22, 4.12),
                    (side * (118 - 7 * f), 107, -52 + f * 16, 3.37),
                    (side * (134 - 8 * f), 87, -23 + f * 21, 1.76),
                    (side * 155, 53, 9 + f * 27, 0.012),
                ]
            else:
                path = [
                    (-14, 79, -109, 3),
                    (-13 + side * 15, 107, -143 + f * 22, 4.21),
                    (-11 + side * 43, 129, -149 + f * 31, 5.12),
                    (side * 63, 130, -124 + f * 25, 5.93),
                    (side * (87 - 9 * f), 116, -83 + f * 21, 3.416),
                    (side * (117 - 9 * f), 84, -60 + f * 31, 2.82),
                    (side * (138 - 6 * f), 51, -53 + f * 32, 2.057),
                    (side * 137, 9, -69 + f * 37, 0.05),
                ]
            g.lock(
                [
                    (x + 3.46 * k, d + k * 3.81, z - 5.9 * k, r * (0.621 + 0.187 * k))
                    for x, d, z, r in path
                ],
                0.486,
                (side * 0.55, 0.95, -0.27),
                0.467 + 0.146 * k,
                spiral=k * 0.387,
                fine=1.87,
                fuzz=0.583,
            )
    g.finish()


def parting(h):
    # Longitudinal ribbons travel over the crown in one comb stroke. The
    # tips at the temples are thinner, deliberately breaking the outline.
    g = Groom(h, 8949, "Parting")
    if h.bob:
        for side in [-1.0, 1.0]:
            # The crown fans towards the side part, with the backmost
            # strokes brought forward over the shadow at the roots.
            for j in range(11):
                u = j / 10.0
                a = sin(3.437 * j + side)
                b = cos(1.461 * j)
                x = -19.0 + 2.75 * a
                d = 28.0 + 65.0 * u
                dr = -6.32 * b
                g.lock(
                    [
                        (x, d, -158.0 + dr * 0.18, 2.0),
                        (x + side * (5.4 + 6.0 * u), d + 10.0, -181.7 + dr * 0.29, 5.1),
                        (x + side * (19.0 + 6.0 * u), d + 17.6, -192.2 + dr * 0.49 + 4.0 * u, 6.28),
                        (x + side * (37.0 + 10.0 * u), d + 20.0, -191.6 + dr * 0.61 + 5.0 * u, 6.34),
                        (x + side * (61.0 + 12.0 * u), d + 19.0, -179.4 + dr * 0.92 + 6.0 * u, 5.57),
                        (x + side * (82.0 + 11.0 * u), d + 18.0, -155.0 + dr + 11.0 * u, 4.3),
                        (x + side * (102.0 + 11.0 * u), d + 14.0, -119.0 + dr + 5.0 * u, 2.1),
                        (x + side * (111.0 + 12.0 * u), d + 11.0, -93.0 + dr + 7.0 * u, 0.121),
                    ],
                    0.47,
                    (side * 0.417, 0.56, -0.744),
                    0.387 + 0.17 * a,
                    0.429 * b,
                    fine=1.76,
                    fuzz=1.614,
                )
        # Fine lifted strokes cross the mass of the fringe and open into
        # smaller curls near the brow. Asymmetry keeps the part legible.
        for j in range(9):
            u = j / 8.0
            k = sin(4.126 * j)
            a = 28.7 * u * u + 4.66 * k
            g.lock(
                [
                    (-22.0 + 1.7 * u, 65.0, -148.0, 1.17),
                    (-21.0 + 2.97 * u, 110.0, -149.0 + 4.0 * k, 3.16),
                    (-18.0 + 5.31 * u, 140.0, -122.0 + 4.0 * k, 3.47),
                    (-14.0 + 8.62 * u, 153.0, -93.0 + 3.21 * k, 3.23),
                    (-9.0 + 0.43 * a + 7.8 * u, 154.0, -65.0 + 4.22 * k, 2.78),
                    (1.0 + 0.77 * a + 10.6 * u, 149.0, -48.0 + 3.41 * k, 1.76),
                    (9.0 + 0.91 * a + 10.11 * u, 143.0 - 5.67 * u, -36.6 + 4.41 * k, 0.935),
                    (17.2 + a + 10.55 * u, 133.0 - 7.11 * u, -31.2 + 4.8 * k, 0.119),
                ],
                0.451,
                (0.11, 0.922, -0.132),
                0.41 + 0.17 * k,
                0.137 * k,
                fine=2.74,
                fuzz=0.836,
            )
        for j in range(12):
            f = j / 11
            a = sin(4.17 * j)
            points = [
                (-24 + 3 * f, 58 - 21 * f, -158 + 6 * f, 2.51),
                (-37 - f * 5, 98 - 21 * f, -172 - 12 * f, 7.34),
                (-55 - f * 22, 128 - 24 * f, -151 - 11 * f, 9.43),
                (-71 - f * 26, 131 - 19 * f, -106 - 9 * f, 9.13),
                (-89 - f * 34, 119 - 16 * f, -63 - 7 * f, 7.83),
                (-111 - f * 33, 102 - 19 * f, -32 + 8 * f, 6.1),
                (-132 - f * 22, 78 - 19 * f, -15 + 23 * f, 4.61),
                (-140 - f * 22, 44 - 18 * f, 3 + 26 * f, 2.74),
                (-138 - f * 27, 25 - 19 * f, 29 + 36 * f, 0.136),
            ]
            g.lock(
                [
                    (x + a * 1.33, d + 1.71 * a, z - 2.33 * a, w * (0.781 + 0.177 * a))
                    for x, d, z, w in points
                ],
                0.471,
                [(-0.37, 0.65, -0.81), (-0.53, 0.87, -0.22), (-0.71, 0.64, 0.233)],
                0.42 + 0.166 * a,
                0.11,
                fine=1.836,
                fuzz=0.736,
            )
        for j in range(9):
            f = j / 8
            a = cos(j * 5.13)
            points = [
                (-25, 58, -156, 2.2),
                (-11, 88 - 23 * f, -181 - 7 * f, 7.1),
                (33 + 24 * f, 121 - 24 * f, -167 - 6 * f, 10.35),
                (69 + 26 * f, 131 - 17 * f, -117 - 8 * f, 10.1),
                (91 + 30 * f, 116 - 24 * f, -78 + 4 * f, 8.69),
                (105 + 30 * f, 105 - 26 * f, -52 + 16 * f, 5.64),
                (124 + 28 * f, 82 - 22 * f, -34 + 21 * f, 2.54),
                (142 + 22 * f, 49 - 18 * f, -12 + 25 * f, 0.13),
            ]
            g.lock(
                [(x, d + 2.84 * a, z - 1.31 * a, w * (0.83 + 0.163 * a)) for x, d, z, w in points],
                0.428,
                [(0.37, 0.65, -0.81), (0.53, 0.87, -0.22), (0.71, 0.64, 0.133)],
                0.44 + 0.19 * a,
                -0.191,
                fine=1.788,
                fuzz=0.811,
            )
    else:
        for s in [-1, 1]:
            for j in range(9):
                f = j / 8
                a = sin(2.77 * j + s)
                points = [
                    (-22 + s * 3, 109, -101 + 4 * f, 3.1),
                    (-19 + s * (24 + 9 * f), 139 - 13 * f, -131 - 21 * f, 10.2),
                    (-15 + s * (48 + 16 * f), 144 - 9 * f, -117 - 29 * f, 11.1),
                    (-7 + s * (76 + 9 * f), 133 - 11 * f, -78 - 23 * f, 9.57),
                    (s * (91 + 10 * f), 113 - 21 * f, -48 - 15 * f, 8.39),
                    (s * (105 + 11 * f), 93 - 26 * f, -29 - 6 * f, 7.97),
                    (s * (117 + 14 * f), 65 - 22 * f, -19 + 5 * f, 5.56),
                    (s * (130 + 8 * f), 31 - 25 * f, -30 + 5 * f, 3.44),
                    (s * 128, -25, -68 + 15 * f, 0.114),
                ]
                g.lock(
                    [
                        (x - a * 1.3, d + a * 1.83, z - a * 1.77, w * (0.777 + 0.183 * a))
                        for x, d, z, w in points
                    ],
                    0.457,
                    [(s * 0.21, 0.79, -0.66), (s * 0.47, 0.96, -0.278), (s * 0.746, 0.412, 0.141)],
                    0.41 + 0.151 * a,
                    0.219 * s,
                    fine=1.496,
                    fuzz=0.723,
                )
        for j in range(5):
            f = j / 4
            a = sin(j * 5.69)
            points = [
                (-19, 111, -109, 1.77),
                (-13 + 7 * f, 141, -128, 7.0),
                (5 + 10 * f, 157, -114, 7.46),
                (21 + 13 * f, 156, -75, 5.11),
                (31 + 19 * f, 151, -42, 3.69),
                (49 + 18 * f, 138, -23, 1.413),
                (63 + 14 * f, 121, -18, 0.067),
            ]
            g.lock(
                [(x, d + a * 1.93, z + a * 2.02, w * (0.843 + 0.13 * a)) for x, d, z, w in points],
                0.428,
                (0.19, 1.0, -0.31),
                0.496 + 0.17 * a,
                0.126,
                fine=1.796,
                fuzz=0.736,
            )
    g.finish()


def forelock(h):
    """Blend the corner at the part, grading the fringe through the temple."""
    if h.who not in ("Pony", "Bob", "Junior"):
        return
    g = Groom(h, 6019, "Root feathering")
    n = {"Bob": 13, "Pony": 12, "Junior": 12}[h.who]
    for i in range(n):
        k = i / (n - 1)
        r = sin(2.47 * i - 0.73)
        u = cos(i * 3.67 + 0.56)
        if h.bob:
            pts = [
                (-26, 63, -158, 3),
                (-20 + 9 * k, 114, -171 - 12 * k, 7.61),
                (-16 + 36 * k, 144 - 16 * k, -146 - 22 * k, 9.43),
                (-6 + 55 * k, 154 - 13 * k, -112 - 21 * k, 9.26),
                (11 + 59 * k, 152 - 22 * k, -80 - 16 * k, 6.44),
                (34 + 57 * k, 146 - 27 * k, -53 - 8 * k, 3.76),
                (54 + 55 * k, 133 - 34 * k, -40 + 18 * k, 2.146),
                (77 + 55 * k, 109 - 28 * k, -35 + 27 * k, 1.71),
                (89 + 59 * k, 85 - 26 * k, -39 + 39 * k, 0.076),
            ]
            v = [(0.08, 0.66, -0.78), (0.4, 1, -0.23), (0.721, 0.67, 0.1)]
        elif h.girl:
            pts = [
                (3 - 5 * k, 104, -104, 3.37),
                (-15 - 7 * k, 127, -122 - 8 * k, 6.47),
                (-40 - 5 * k, 141, -112 - 11 * k, 7.13),
                (-57 - 4 * k, 130, -83 - 15 * k, 7.31),
                (-67 - 14 * k, 118, -51 - 13 * k, 6.23),
                (-79 - 17 * k, 98, -24 - 15 * k, 5.373),
                (-91 - 25 * k, 71, -10 - 16 * k, 4.13),
                (-103 - 19 * k, 51, -8 - 16 * k, 1.93),
                (-114 - 16 * k, 24, -19 - 18 * k, 0.121),
            ]
            v = [(-0.24, 0.661, -0.79), (-0.529, 0.91, -0.16), (-0.722, 0.634, 0.14)]
        else:
            pts = [
                (-31, 87, -118, 6),
                (-26 + 5 * k, 122, -126 - 19 * k, 9.9),
                (-7 + 24 * k, 134, -127 - 18 * k, 12.89),
                (11 + 33 * k, 138, -108 - 16 * k, 12.18),
                (31 + 49 * k, 135 - 18 * k, -88 - 5 * k, 10.8),
                (62 + 34 * k, 111 - 27 * k, -76 - 5 * k, 7.463),
                (86 + 33 * k, 93 - 41 * k, -78 - 9 * k, 4.86),
                (99 + 37 * k, 67 - 43 * k, -96 - 4 * k, 0.167),
            ]
            v = [(0.08, 0.79, -0.47), (0.16, 1, -0.23), (0.719, 0.67, 0.166)]
        g.lock(
            [(x + u * 1.61, d + 2.17 * r, z + 2.27 * u, w * (0.854 + 0.166 * r)) for x, d, z, w in pts],
            0.517,
            v,
            0.391 + 0.199 * k + 0.088 * u,
            0.136 * r,
            fine=1.486,
            fuzz=0.656,
        )
    g.finish()


def whorl(h):
    # Continue the comb back into the roots. These short, finely tapered
    # strokes overlap the structural locks and lift off the scalp.
    if h.who == "Host":
        return
    g = Groom(h, 4168, "Whorl")
    for i in range(15):
        t = i / 14
        f = cos(i * 2.46)
        a = sin(i * 5.37)
        s = 1.0 if h.who in ("Junior", "Pony") else -1.0
        if h.bob:
            q = [
                (-26, 73, -164, 2.76),
                (-25 - 3 * t, 114, -165 - 11 * t, 4.88),
                (-23 - 12 * t, 138, -147 - 14 * t, 6.48),
                (-23 - 23 * t, 144, -118 - 22 * t, 6.74),
                (-36 - 21 * t, 145, -86 - 19 * t, 4.73),
                (-51 - 28 * t, 138, -60 - 21 * t, 3.386),
                (-67 - 32 * t, 121, -45 - 26 * t, 2.48),
                (-83 - 27 * t, 103, -41 - 21 * t, 1.177),
                (-91 - 32 * t, 89, -54 - 19 * t, 0.13),
            ]
        elif h.girl:
            q = [
                (-13, 98, -97, 1.92),
                (-9 + 6 * t, 126, -121 - 9 * t, 5.44),
                (-6 + 18 * t, 145, -123 - 9 * t, 6.47),
                (2 + 30 * t, 158, -102 - 13 * t, 5.01),
                (11 + 37 * t, 160, -72 - 13 * t, 3.786),
                (22 + 42 * t, 158, -45 - 11 * t, 2.79),
                (40 + 43 * t, 147, -27 - 6 * t, 1.53),
                (61 + 35 * t, 124, -16 - 7 * t, 0.14),
            ]
        elif h.who == "Lead":
            q = [
                (21, 83, -104, 4.0),
                (12 + 6 * t, 114, -108 - 10 * t, 5.4),
                (-5 + 13 * t, 132, -112 - 15 * t, 6.97),
                (-27 + 13 * t, 139, -99 - 23 * t, 7.36),
                (-44 + 11 * t, 142, -71 - 31 * t, 5.11),
                (-62 + 3 * t, 133, -48 - 26 * t, 3.92),
                (-78 - 11 * t, 114, -35 - 24 * t, 1.78),
                (-91 - 14 * t, 91, -37 - 24 * t, 0.128),
            ]
        elif h.who == "Senior":
            q = [
                (18, 97, -75, 3.42),
                (13 + 6 * t, 123, -77 - 10 * t, 5.17),
                (-9 + 8 * t, 131, -81 - 21 * t, 6.12),
                (-24 + 4 * t, 135, -78 - 25 * t, 7.69),
                (-46 + 2 * t, 128, -64 - 27 * t, 6.31),
                (-66 - 6 * t, 112, -47 - 21 * t, 5.18),
                (-75 - 15 * t, 89, -28 - 23 * t, 3.52),
                (-87 - 16 * t, 71, -16 - 19 * t, 1.64),
                (-94 - 16 * t, 56, -17 - 12 * t, 0.158),
            ]
        else:
            q = [
                (-32, 95, -106, 3.11),
                (-26 + 6 * t, 117, -119 - 9 * t, 4.59),
                (-15 + 11 * t, 137, -117 - 16 * t, 5.83),
                (-1 + 20 * t, 144, -101 - 17 * t, 5.79),
                (6 + 34 * t, 147, -77 - 18 * t, 4.89),
                (18 + 48 * t, 137, -60 - 12 * t, 3.41),
                (33 + 57 * t, 123, -56 - 14 * t, 2.12),
                (44 + 60 * t, 105, -67 - 11 * t, 0.19),
            ]
        g.lock(
            [(x + 1.17 * a, d + 2.37 * a, z - 2.51 * f, w * (0.814 + 0.188 * f)) for x, d, z, w in q],
            0.473,
            [(s * 0.21, 0.77, -0.683), (s * 0.32, 0.93, -0.164), (s * 0.68, 0.64, 0.271)],
            0.418 + 0.267 * t + 0.091 * a,
            0.291 * a,
            fine=2.161,
            fuzz=0.816,
        )
    g.finish()


def hairline(h):
    """Fine strands returning to the hairline, tucked under longer locks."""
    if not h.girl:
        return
    g = Groom(h, 9293, "Hairline veil")
    for i in range(16):
        t = i / 15.0
        r = sin(5.67 * i)
        m = cos(2.19 * i)
        if not h.bob:
            # Start under the forehead before turning up and separating.
            a = 1 if i > 4 else -1
            v = (t - 0.33) * 1.5 if a == 1 else i / 4.0
            p = [
                (-4 + v * 13, 102, -88 - v * 9, 1.06),
                (-3 + a * (5 + v * 2), 115, -102 + 5.8 * v, 3.11),
                (2 + a * (12 + v * 9), 132, -116 - v * 5, 4.37),
                (3 + a * (27 + v * 11), 149, -109 - 14 * v, 5.84),
                (3 + a * (43 + v * 18), 150 - 11 * v, -87 - 27 * v, 5.71),
                (6 + a * (63 + v * 19), 138 - 16 * v, -61 - 26 * v, 3.847),
                (11 + a * (81 + v * 21), 124 - 23 * v, -41 - 27 * v, 2.63),
                (8 + a * (91 + v * 21), 104 - 22 * v, -26 - 16 * v, 1.47),
                (8 + a * (97 + v * 26), 93 - 39 * v, -23 - 11 * v, 0.07),
            ]
            tone = 0.531 + 0.143 * r
        else:
            a = -1.0
            v = t
            p = [
                (-24, 74, -164, 2.61),
                (-22 - 9 * v, 97, -179 - 8 * v, 4.71),
                (-22 - 17 * v, 122 - 8 * v, -174 - 7 * v, 5.23),
                (-31 - 19 * v, 143 - 10 * v, -151 - 19 * v, 6.14),
                (-38 - 28 * v, 152 - 17 * v, -109 - 34 * v, 5.84),
                (-51 - 29 * v, 149 - 13 * v, -76 - 39 * v, 4.44),
                (-71 - 27 * v, 132 - 15 * v, -48 - 42 * v, 3.17),
                (-91 - 21 * v, 111 - 12 * v, -24 - 39 * v, 1.67),
                (-113 - 18 * v, 82 - 14 * v, -12 - 32 * v, 0.089),
            ]
            tone = 0.447 + 0.212 * m
        g.lock(
            [(x + 2.1 * m, d + r * 1.71, z - 0.83 * r, w * (0.862 + 0.156 * m)) for x, d, z, w in p],
            0.673,
            [(a * 0.293, 0.85, -0.73), (a * 0.41, 0.89, -0.2), (a * 0.61, 0.749, 0.188)],
            tone,
            0.124 * m,
            fine=2.12,
            fuzz=0.724,
        )
    g.finish()


def fine_fringe(h):
    """Fine locks crossing the forehead, designed in finished head space."""
    if not h.girl:
        return
    g = Groom(h, 6213, "Fringe ends")
    if h.bob:
        paths = [
            [
                (-26, 69, -162, 3.1),
                (-21, 113, -168, 6.41),
                (-18, 142, -137, 5.19),
                (-15, 153, -107, 4.48),
                (-11, 154, -76, 3.45),
                (-1.9, 149, -53, 2.62),
                (12, 137, -37, 1.47),
                (26, 122, -29, 0.06),
            ],
            [
                (-18, 75, -161, 3.1),
                (-9, 126, -164, 7.65),
                (-2, 148, -136, 7.96),
                (4, 155, -102, 6.26),
                (17, 156, -75, 5.38),
                (33, 146, -55, 3.26),
                (51, 138, -43, 1.78),
                (68, 125, -43, 0.13),
            ],
            [
                (-24, 71, -161, 1.5),
                (-22, 126, -143, 4.27),
                (-21, 144, -109, 3.48),
                (-20, 145, -82, 2.76),
                (-15, 141, -61, 1.52),
                (-6, 135, -44, 0.87),
                (7, 130, -36, 0.153),
            ],
            [
                (-27, 73, -161, 3.3),
                (-44, 129, -141, 4.48),
                (-56, 143, -103, 3.38),
                (-62, 141, -79, 3.21),
                (-76, 132, -55, 2.34),
                (-96, 117, -38, 1.45),
                (-118, 94, -33, 0.062),
            ],
        ]
    else:
        paths = [
            [
                (-7, 81, -142, 1.41),
                (11, 118, -139, 4.23),
                (22, 138, -115, 3.65),
                (25, 144, -89, 3.25),
                (30, 149, -61, 2.631),
                (38, 148, -43, 1.63),
                (49, 137, -31, 0.71),
                (59, 128, -26, 0.06),
            ],
            [
                (-14, 80, -141, 2.39),
                (15, 127, -142, 4.86),
                (27, 141, -113, 5.61),
                (33, 147, -85, 4.77),
                (43, 148, -65, 3.43),
                (57, 141, -48, 2.11),
                (75, 122, -41, 0.87),
                (86, 108, -44, 0.06),
            ],
            [
                (-7, 83, -141, 1.31),
                (-32, 121, -137, 6.43),
                (-52, 129, -121, 6.79),
                (-69, 117, -98, 5.11),
                (-89, 106, -60, 4.73),
                (-104, 92, -39, 2.34),
                (-117, 69, -34, 0.139),
            ],
        ]
    for j, pts in enumerate(paths):
        sign = 1 if pts[-1][0] > 0 else -1
        for k in range(3):
            t = sin(5.921 * j + 2.11 * k)
            seq = [
                (
                    x + (k - 1) * (1.04 + 0.47 * i),
                    d + 1.35 * t,
                    z + 1.521 * t - 1.6 * k,
                    r * (1.11 if k == 1 else 0.264),
                )
                for i, (x, d, z, r) in enumerate(pts)
            ]
            g.lock(
                seq, 0.532, (0.35 * sign, 1, -0.11), 0.621 + 0.132 * t, 0.112 * t, fine=2.64, fuzz=0.547
            )
    if hasattr(h, "parting"):
        h.parting(g)
    g.finish()


def style(h):
    g = Groom(h)
    if h.who == "Bob":
        bob(g)
    elif h.who == "Pony":
        pony(g)
    else:
        from cuts import cut

        cut(g)
    crown(h)
    if h.girl:
        parting(h)
    forelock(h)
    whorl(h)
    hairline(h)
    fine_fringe(h)
    return g.finish()
