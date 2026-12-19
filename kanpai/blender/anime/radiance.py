"""Two-bounce diffuse transport on a world-space probe lattice for the four sets."""

from math import cos, sin, pi, sqrt
from random import Random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SUN = [(-0.52, -0.69, 0.91), (-0.42, -0.74, 0.79), (1, 0.33, 0.68), (0.55, 0.86, 1.1)]


def static(o):
    if o.name.startswith(("Snow.", "Flash")):
        return False
    while o:
        if o.type == "ARMATURE" or o.animation_data:
            return False
        o = o.parent
    return True


def trace(objects, palette, stage):
    # Keep actors and animated particles out of the static transport solution.
    verts, triangles, indices = [], [], []
    albedo = np.power(palette[:, :3], 2.2) * 0.85
    emission = np.zeros_like(albedo)
    for i, o in enumerate(objects):
        if not static(o):
            continue
        c = palette[i, 3]
        if c in (6, 7, 9):
            emission[i] = palette[i, :3] ** 2.2 * (4.0 if c == 6 else 2.9)
        off = len(verts)
        M = o.matrix_world.copy()
        verts.extend(M @ v.co for v in o.data.vertices)
        tris = o.data.loop_triangles
        triangles.extend(tuple(off + j for j in tri.vertices) for tri in tris)
        indices.extend([i] * len(tris))
    tree = BVHTree.FromPolygons(verts, triangles, all_triangles=True)
    light = Vector(SUN[stage]).normalized()
    sky = Vector(
        [
            (0.076, 0.081, 0.164),
            (0.076, 0.081, 0.164),
            (0.43, 0.563, 0.803),
            (0.056, 0.112, 0.295),
        ][stage]
    )
    key = Vector(
        [(2.5, 1.55, 0.66), (2.5, 1.55, 0.66), (2.2, 1.86, 1.52), (0.54, 0.69, 1.37)][stage]
    )
    rng = Random(34561)

    def path(p, d, depth):
        hit, n, tri, _ = tree.ray_cast(p, d, 36.0)
        if hit is None:
            return sky * (0.32 + 0.68 * max(0, d.z))
        if n.dot(d) > 0:
            n.negate()
        q = hit + n * 0.0015
        cosine = n.dot(light)
        irr = Vector()
        if cosine > 0 and tree.ray_cast(q, light, 19.0)[2] is None:
            irr = key * cosine
        if depth:
            # Adding a uniform sphere sample to the normal and normalizing
            # yields cosine-weighted hemispherical sampling for Lambertian BRDFs.
            z = rng.uniform(-1, 1)
            r = sqrt(1 - z * z)
            theta = rng.random() * 2 * pi
            nd = (n + Vector((r * cos(theta), r * sin(theta), z))).normalized()
            irr += path(q, nd, depth - 1)
        obj = indices[tri]
        return Vector(emission[obj]) + Vector(albedo[obj]) * irr

    low, high = [
        ((-2, -1.6, 0.14), (2, 1.8, 2.2)),
        ((-2, -0.96, 0.14), (2, 1.27, 2.25)),
        ((-1.88, -2.4, 0.14), (1.88, 1.66, 2.15)),
        ((-3.4, -0.8, 0.14), (4.1, 1.0, 2.34)),
    ][stage]
    nx, ny, nz = (14, 11, 8)
    N = 96
    result = np.empty((nz, ny, nx, 4, 3), "f")
    directions = []
    for k in range(N):
        z = 2 * (k + 0.5) / N - 1
        theta = k * 2.399963
        r = sqrt(1 - z * z)
        directions.append(Vector((r * cos(theta), r * sin(theta), z)))
    # Constant + three first-order diffuse spherical harmonic coefficients.
    basis = np.c_[np.ones(N), np.array(directions) * 2].T / N
    for j, y, x in np.ndindex(nz, ny, nx):
        pos = Vector(
            tuple(
                a + (b - a) * k / (n - 1) for a, b, k, n in zip(low, high, (x, y, j), (nx, ny, nz))
            )
        )
        result[j, y, x] = basis @ np.minimum(3, np.array([path(pos, d, 1) for d in directions]))
    assert np.isfinite(result).all() and np.any(result[..., 0, :] > 0)
    print(
        "GI",
        len(triangles),
        "triangles",
        N * nx * ny * nz,
        "primary rays; mean radiance",
        result[..., 0, :].mean((0, 1, 2)),
        flush=True,
    )
    return low, high, (nx, ny, nz), result


def install(ctx, program, objects, materials, stage):
    low, high, shape, values = trace(objects, materials, stage)
    program["boxLow"] = low
    program["boxHigh"] = high
    textures = []
    for i, name in enumerate(["ambient", "east", "north", "upward"]):
        tex = ctx.texture3d(shape, 3, np.ascontiguousarray(values[:, :, :, i, :]), dtype="f4")
        tex.repeat_x = tex.repeat_y = tex.repeat_z = False
        program[name] = 2 + i
        textures.append(tex)
    return textures


class DynamicBounce:
    """Rebuild a directional 3D field from the current light-visible surfaces."""

    def __init__(self, ctx, film, screen, shader):
        import moderngl as gl

        self.grid = (40, 32, 24)
        self.ctx = ctx
        self.flux = ctx.texture(film.depth.size, 4)
        self.planes = ctx.texture(film.depth.size, 4, dtype="f2")
        for tex in (self.flux, self.planes):
            tex.filter = (gl.NEAREST, gl.NEAREST)
        film.shadow = ctx.framebuffer([self.flux, self.planes], film.depth)
        self.program = ctx.program(vertex_shader=screen, fragment_shader=shader("transfer.frag"))
        self.plane = ctx.vertex_array(self.program, [])
        gx, gy, gz = self.grid
        self.textures = []
        self.out = ctx.framebuffer([ctx.texture((gx * gz, gy), 4, dtype="f2") for _ in range(2)])
        self.program["grid"] = self.grid
        self.program["flux"] = 6
        self.program["planes"] = 7
        self.program["lamp"] = [
            (2.64, 1.38, 0.52),
            (2.64, 1.38, 0.52),
            (1.95, 1.77, 1.38),
            (0.48, 0.65, 1.1),
        ][film.stage]
        for i, name in enumerate(["indirectPower", "indirectVector"]):
            tex = ctx.texture3d(self.grid, 4, dtype="f2")
            tex.repeat_x = tex.repeat_y = tex.repeat_z = False
            self.textures.append(tex)
            film.ink[name] = i + 6
        self.low = film.ink["boxLow"].value
        self.high = film.ink["boxHigh"].value
        self.ink = film.ink
        self.walk = film.stage == 3
        self.previous = None

    def update(self, lightvp, centre):
        import moderngl as gl

        self.ctx.disable(gl.DEPTH_TEST)
        self.out.use()
        self.flux.use(6)
        self.planes.use(7)
        low, high = self.low, self.high
        if self.walk:
            low = (centre.x - 1, low[1], low[2])
            high = (centre.x + 1, high[1], high[2])
        self.ink["bounceLow"] = self.program["low"] = low
        self.ink["bounceHigh"] = self.program["high"] = high
        self.program["vp"].write(np.asarray(lightvp, "f").T.tobytes())
        self.program["inverseVP"].write(np.asarray(lightvp.inverted(), "f").T.tobytes())
        self.plane.render(vertices=3)
        nx, ny, nz = self.grid
        for i, tex in enumerate(self.textures):
            samples = np.frombuffer(
                self.out.read(attachment=i, components=4, dtype="f2"), np.float16
            ).reshape(ny, nz, nx, 4)
            tex.write(np.ascontiguousarray(samples.transpose(1, 0, 2, 3)))
            tex.use(i + 6)
            if i == 0:
                current = samples[..., :3].astype("f")
                assert np.isfinite(current).all() and current.max() > 0
                if self.previous is not None and not hasattr(self, "measured"):
                    change = float(np.mean(abs(current - self.previous)))
                    print("Dynamic GI, mean RGB change", change, flush=True)
                    self.measured = True
                self.previous = current
        self.ctx.enable(gl.DEPTH_TEST)
