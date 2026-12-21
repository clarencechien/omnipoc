"""Measure moving deformed lids, mouth rims and pupils in head space.

These are anatomical checks on projected loop order at each edit time.
They don't estimate the artistic quality of the expressions.
"""

import json, sys
from pathlib import Path
import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from actor import Actor
from studio import clear
from performer import keys, lip_contact
from blocking import Take
from sizing import CHART
from timeline import DURATIONS


def mesh_positions(ob):
    v = np.empty((len(ob.data.vertices), 3), "f")
    ob.data.vertices.foreach_get("co", v.ravel())
    return v


class Aperture:
    """Preserve which edge is the upper one, even at the peak of a blink."""

    def __init__(self, mesh, start, loop):
        self.slice = slice(start, start + len(loop))
        q = mesh[self.slice]
        # Fail rather than silently measure another ring after topology changes.
        np.testing.assert_allclose(q, loop, atol=2.0e-6)
        x = q[:, 0]
        i, j = int(np.argmin(x)), int(np.argmax(x))
        one = np.arange(i, i + (j - i) % len(x) + 1) % len(x)
        two = np.arange(i, i - (i - j) % len(x) - 1, -1) % len(x)
        self.paths = (one, two) if q[one, 2].mean() > q[two, 2].mean() else (two, one)
        for path in self.paths:
            assert np.diff(x[path]).min() > -1.0e-6

    def measure(self, mesh, center=None):
        q = mesh[self.slice] * 1000.0
        x = q[:, 0]
        u = x.min() + np.linspace(0.12, 0.88, 39) * np.ptp(x)
        if center is not None:
            u = np.r_[u, 1000.0 * center.x]
        top, bottom = [np.interp(u, x[path], q[path, 2]) for path in self.paths]
        gap = top - bottom
        if center is None:
            return gap
        z = center.z * 1000.0
        return gap[:-1], float(min(top[-1] - z, z - bottom[-1], u[-1] - x.min(), x.max() - u[-1]))


class Catchlight:
    """Small corneal patch whose transform varies independently of the iris."""

    def __init__(self, obj, graph):
        self.obj = obj
        surface = obj.evaluated_get(graph)
        data = mesh_positions(surface)
        self.points = np.column_stack((data, np.ones(len(data))))
        self.faces = [list(f.vertices) for f in surface.data.loop_triangles]
        assert self.faces

    def intersects(self, tree, graph, skull):
        transform = skull @ self.obj.evaluated_get(graph).matrix_world
        vertices = self.points @ np.asarray(transform)[:3].T
        light = BVHTree.FromPolygons(vertices.tolist(), self.faces, all_triangles=True)
        return bool(tree.overlap(light))


class LidStrip:
    """Connected band from the orbital boundary to the wet rim."""

    def __init__(self, skin, perimeter, aperture, side):
        graph = bpy.context.evaluated_depsgraph_get()
        self.lights = [
            Catchlight(ob, graph)
            for ob in bpy.context.scene.objects
            if ob.name.startswith("Corneal glint" + side)
        ]
        assert len(self.lights) == 2
        n = len(perimeter)
        rings = aperture.slice.start - 13 * n
        indices = np.r_[perimeter, np.arange(rings, aperture.slice.stop)]
        assert len(indices) == 15 * n
        assert n % 2 == 0
        rim = skin[aperture.slice]
        outer = int(np.argmax(rim[:, 0]))
        pair = (2 * outer - np.arange(n)) % n
        self.indices = indices
        self.pair = pair
        self.n = n
        # Use one consistently oriented diagonal in each quad. Adjacent
        # triangles and the common boundary of a closed eye are allowed
        # to touch. All other intersections are reported.
        grid = []
        for j in range(14):
            for i in range(n):
                p = j * n + i
                q = j * n + (i + 1) % n
                grid.extend([(p, q, q + n), (p, q + n, p + n)])
        self.grid = grid
        self.face = np.array(grid)
        self.sealed = self.face.copy()
        mask = self.sealed >= n * 14
        self.sealed[mask] = 14 * n + np.minimum(np.arange(n), pair)[self.sealed[mask] - 14 * n]

    def measure(self, mesh, blink, graph, skull):
        points = mesh[self.indices]
        seam = points[-self.n :]
        error = 1000 * np.linalg.norm(seam - seam[self.pair], axis=-1)
        # Partner indices are coincident only at exact closure.
        joined = blink > 0.99999 and error.max() < 0.001
        topology = self.sealed if joined else self.face
        tree = BVHTree.FromPolygons(points.tolist(), self.grid, all_triangles=True)
        contacts = [i for i, light in enumerate(self.lights) if light.intersects(tree, graph, skull)]
        hits = tree.overlap(tree)
        if not hits:
            return [], float(error.max()), contacts
        x = np.asarray(hits)
        x = x[x[:, 0] < x[:, 1]]
        adj = (topology[x[:, 0], :, None] == topology[x[:, 1], None, :]).any(axis=(1, 2))
        return x[~adj].tolist(), float(error.max()), contacts


def borders(a):
    h = a.head
    vs, _, base_faces, sockets, oral = h.surface()
    exterior = np.unique([k for f in base_faces for k in f])
    base = bpy.data.objects["Face | orbital and oral rings"]
    pos = mesh_positions(base)
    # The last vertex closes the palate, preceded by the oral and ocular
    # loops. Check the neutral points against the drawing-space basis.
    i = len(pos) - 1
    mouth = h.lips(vs[oral])[0]
    i -= mouth.size // 3
    lips = Aperture(pos, i + 16 * mouth.shape[1], h.xyz(mouth[16]))
    eyes = {}
    for s, tag in ((1, ".L"), (-1, ".R")):
        rings = h.lid(vs[sockets[s]], s)[0]
        i -= rings.size // 3
        eyes[tag] = Aperture(pos, i + 13 * rings.shape[1], h.xyz(rings[13]))
        corners = np.searchsorted(exterior, sockets[s])
        np.testing.assert_allclose(pos[corners], h.xyz(vs[sockets[s]]), atol=2.0e-6)
        eyes[tag].band = LidStrip(pos, corners, eyes[tag], tag)
    return base, lips, eyes


class Spectacles:
    """Check rigid lens and rim geometry against the animated skin in skull space.

    The temple and pad are intended to touch the face. They are not part
    of the five optical components measured here.
    """

    def __init__(self, actor, face, graph):
        self.hits = []
        self.parts = {}
        self.samples = 0
        if actor.who not in ("Lead", "Senior"):
            return
        rim = "Wire rim" if actor.who == "Senior" else "Acetate rim"
        for ob in bpy.context.scene.objects:
            if ob.name.split(".")[0] not in ("Lens", rim, "Bridge"):
                continue
            assert ob.parent == face.parent and ob.type == "MESH"
            np.testing.assert_allclose(ob.matrix_local, face.matrix_local, atol=1.0e-6)
            self.parts[ob.name] = BVHTree.FromObject(ob, graph)
        assert len(self.parts) == 5, list(self.parts)

    def check(self, face, graph, edit):
        if not self.parts:
            return
        skin = BVHTree.FromObject(face, graph)
        for key, glass in self.parts.items():
            overlap = skin.overlap(glass)
            self.samples += 1
            if overlap:
                self.hits.append([edit, key, len(overlap)])

    def report(self):
        return dict(parts=sorted(self.parts), samples=self.samples, intersections=self.hits)


def sample(work, s, a, bounds, shot):
    name = a.who
    t = Take(work / "motion", shot, name)
    a.ctrl.animation_data_clear()
    for k, v in t.controls.items():
        keys(a.ctrl, '["' + k + '"]', v, "Acting")
    s.frame_end = t.F
    ob, mouth, eyes = bounds
    glasses = Spectacles(a, ob, bpy.context.evaluated_depsgraph_get())
    closed = []
    opened = []
    oral = []
    closures = []
    jaw = []
    lids = []
    min_eye = []
    drift = []
    pupil_outside = []
    orbital_checks = 0
    orbital_hits = []
    light_hits = []
    sealed = []
    for j in range(t.output):
        clock = 1.0 + j * t.F / t.output
        s.frame_set(int(clock), subframe=clock - int(clock))
        g = bpy.context.evaluated_depsgraph_get()
        glasses.check(ob, g, j + 1)
        ctrl = a.ctrl.evaluated_get(g)
        mesh = mesh_positions(ob.evaluated_get(g))
        assert np.isfinite(mesh).all()
        gap = mouth.measure(mesh)
        oral.append([float(gap.min()), float(gap.max())])
        jaw.append(float(ctrl["jaw"]))
        lids.append(float(ctrl["blink"]))
        if j in t.closures:
            closures.append(
                dict(
                    edit=j + 1,
                    cue=t.closures[j],
                    jaw=round(jaw[-1], 7),
                    gap_mm=round(float(gap.max()), 5),
                )
            )
        skull = a.anchor.evaluated_get(g).matrix_world.inverted()
        for side, border in eyes.items():
            collisions, seam, glints = border.band.measure(mesh, ctrl["blink"], g, skull)
            if glints:
                light_hits.append([j + 1, side, glints])
            orbital_checks += 1
            if collisions:
                orbital_hits.append([j + 1, side, len(collisions), collisions[0]])
            if ctrl["blink"] >= 1.0:
                sealed.append(seam)
            iris = bpy.data.objects["Limbus | chestnut" + side].evaluated_get(g)
            # The first loop is at 0.05% of the iris radius.
            point = skull @ (iris.matrix_world @ iris.data.vertices[0].co)
            span, margin = border.measure(mesh, point)
            min_eye.append(float(span.min()))
            if ctrl["blink"] >= 0.999:
                closed.append(float(abs(span).max()))
            if ctrl["blink"] <= 0.08 and ctrl["cheek"] <= 0.90:
                opened.append(margin)
                if margin < 0:
                    pupil_outside.append([j + 1, side, round(margin, 4)])
        index = clock - 1.0
        drift.append(
            max(
                abs(float(ctrl[k]) - float(np.interp(index, np.arange(len(track)), track)))
                for k, track in t.controls.items()
            )
        )
    assert opened and len(closures) == len(t.closures)
    crossing = np.diff((np.array(lids) >= 0.55).astype(int))
    intervals = [
        int(b - a) for a in np.where(crossing < 0)[0] for b in np.where(crossing > 0)[0] if b > a
    ]
    return dict(
        frames=t.output,
        bilabials=closures,
        max_jaw_step=round(float(abs(np.diff(jaw)).max()), 6),
        shortest_reopening=min(intervals, default=None),
        max_input_error=round(max(drift), 7),
        signed_lip_min_mm=round(min(x[0] for x in oral), 5),
        lip_max_mm=round(max(x[1] for x in oral), 5),
        signed_lid_min_mm=round(min(min_eye), 5),
        closed_samples=len(closed),
        closed_gap_max_mm=round(max(closed, default=0.0), 5),
        open_samples=len(opened),
        pupil_margin_min_mm=round(min(opened), 5),
        pupil_outside=pupil_outside,
        glasses=glasses.report(),
        eyelids=dict(
            samples=orbital_checks,
            intersections=orbital_hits,
            catchlight_samples=2 * orbital_checks,
            catchlight_hits=light_hits,
            shut=len(sealed),
            shut_pair_max_mm=round(max(sealed, default=0.0), 6),
        ),
    )


def main():
    path, *actors = sys.argv[sys.argv.index("--") + 1 :]
    work = Path(path).resolve()
    records = {}
    for name in actors or CHART:
        s = clear()
        a = Actor(name).setup(["face"])
        bounds = borders(a)
        lip_contact(a)
        for shot in DURATIONS:
            tag = shot + "-" + name
            if not (work / "motion" / (tag + ".npz")).is_file():
                continue
            result = sample(work, s, a, bounds, shot)
            records[tag] = result
            print("FACE", tag, result, flush=True)
    if not actors:
        assert len(records) == 18
        (work / "expressions.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    main()
