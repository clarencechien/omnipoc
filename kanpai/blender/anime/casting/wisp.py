"""Animate the groom in skull space. Forelocks, side pieces, cheek curls,
crown and tail have different inertia. Use material curve points as collision
segments, with the actual taper. No screen-facing cards or alpha textures.
"""

import ctypes as C
import json, time
from pathlib import Path
import numpy as np
from joints import length, smooth, lowpass, T, mul
from deform import world


def head_frame(a):
    t = a.take
    return world(t, t.at("Skull", 1)), t.world[:, :3, :3] @ t.R["Skull"]


def volumes(a):
    # Skin, collar, yoke, upper arms and upper back in the moving head frame.
    t = a.take
    origin = t.at("Skull", 1)
    rot = T(t.R["Skull"])
    parts = []

    def local(v):
        return mul(rot, v - origin)

    def add(p, r, q, s):
        radii = np.ones((t.F, 1))
        parts.append(np.concatenate([local(p), r * radii, local(q), s * radii], 1))

    neck = t.at("Neck")
    pivot = t.at("Skull")
    chest = t.at("Chest")
    span = a.scale * a.block.neck
    add(pivot, span * 0.87, neck, span * 1.11)
    upper = {
        "Pony": 0.078,
        "Bob": 0.081,
        "Junior": 0.094,
        "Lead": 0.096,
        "Senior": 0.15,
        "Host": 0.134,
    }[a.who]
    add(neck, span * 1.27, chest, upper)
    for sign in (".L", ".R"):
        arm = t.at("Arm" + sign)
        elbow = t.at("Forearm" + sign)
        r = a.scale * a.block.arm[0] * 1.22
        collar = neck + 0.172 * (chest - neck)
        add(collar, span * 1.418, 0.92 * arm + 0.08 * elbow, r * 1.26)
        add(arm, r, elbow, r)
        mid = 0.56 * neck + 0.44 * chest
        add(mid, upper * 0.76, 0.82 * arm + 0.18 * elbow, r)
    return np.stack(parts, axis=1)


def controls(who, tag, x, q):
    n = q.shape[0]
    rad = length(q - x[:, None]).max(1)
    distance = np.r_[0, np.cumsum(length(np.diff(x, axis=0)))]
    size = distance[-1]
    t = distance / max(size, 0.00001)
    loose = smooth((t - 0.087) / 0.884)
    amount = smooth((size - 0.039) / 0.194)
    k = 0.39 + 0.61 * amount
    if tag == "High pony":
        # The elastic turns with the skull. Let the end trail a turn
        # without losing the wide shape and little hook of each tip.
        flex = smooth((t - 0.069) / 0.787)
        delay = 0.174 + 1.16 * loose**1.37
        limit = 0.098 * flex**1.32
        drag = 12.76
        spring = 96.0 + 176.0 * (1.0 - flex)
    elif tag.startswith("Tendril"):
        flex = smooth((t - 0.112) / 0.82)
        delay = 0.137 + 0.99 * loose
        limit = 0.0287 * flex
        drag = 15.0
        spring = 141.0 + 367.0 * (1.0 - flex)
    elif tag in ("Face framing", "Crown wisps"):
        flex = smooth((t - 0.28) / 0.69)
        delay = (0.266 + 0.53 * loose) * k
        limit = 0.0068 * flex * k
        drag = 23.0
        spring = 534.0 + 186 * (1.0 - flex)
    else:
        side = 1.0 - smooth((x[:, 2] + 0.139) / 0.175)
        lower = who == "Bob"
        flex = smooth((t - 0.149) / 0.82)
        if lower:
            delay = k * (0.28 + 0.64 * side) * (0.339 + 0.661 * loose)
            limit = flex * (0.005 + 0.0198 * side) * k
            drag = 17.0
            spring = 238.0 + 284 * (1.0 - flex) + 144 * (1 - side)
        else:
            delay = k * (0.39 + 0.27 * side) * (0.294 + 0.706 * loose)
            limit = (0.0068 if who == "Junior" else 0.0052) * flex * k
            drag = 23.0
            spring = 537.0 + 311.0 * (1.0 - flex)
    mobility = np.maximum(0.0, delay * flex)
    mobility[:2] = 0.0
    limit[:2] = 0.0
    return np.column_stack([mobility, limit, np.full(n, drag), spring, np.maximum(0.00023, rad)])


def range_map(lengths):
    v = np.r_[0, np.cumsum(lengths)].astype("i4")
    return np.column_stack((v[:-1], v[1:]))


class Bindings:
    """Associate each shell vertex and visible fibre with its guide sample.

    Keep this CPU-only data description independent of the native solver,
    so a reader can attach a portable bake from Blender alone.
    """

    def __init__(self, a):
        self.a = a
        self.tag = a.shot + "-" + a.who
        self.lofts = []
        self.curves = []
        lockpts = []
        radii = []
        data = []
        owners = []
        ranges = []
        point_to_guide = []
        seeds = []
        fibers = []
        elastic = []
        offset = 0
        for label, ob, sizes, groups in a.head.grooms:
            xyz = np.empty((len(ob.data.vertices), 3), "f")
            ob.data.vertices.foreach_get("co", xyz.ravel())
            remap = []
            bases = []
            j = 0
            for n, m in sizes:
                shape = xyz[j : j + n * m].reshape(n, m, 3)
                x = shape.mean(1)
                data.append(controls(a.who, label, x, shape))
                owners.extend([len(lockpts)] * n)
                lockpts.append(x)
                ranges.append(n)
                bases.append(offset)
                remap.append(np.repeat(np.arange(offset, offset + n), m))
                j += n * m
                offset += n
            assert j == len(xyz)
            self.lofts.append((ob, xyz, np.concatenate(remap).astype("i4")))
            for obj, labels, lengths in groups:
                pos = np.empty((sum(lengths), 3), "f")
                r = np.empty(sum(lengths), "f")
                obj.data.attributes["position"].data.foreach_get("vector", pos.ravel())
                obj.data.attributes["radius"].data.foreach_get("value", r)
                self.curves.append((obj, len(r)))
                assert all(sizes[k][0] == n for k, n in zip(labels, lengths))
                point_to_guide.extend(
                    np.arange(bases[k], bases[k] + n, dtype="i4") for k, n in zip(labels, lengths)
                )
                seeds.append(pos)
                radii.append(r)
                fibers.extend(lengths)
                elastic.extend([0.067 if label == "High pony" else 0.0] * len(lengths))
        self.fibers = range_map(fibers)
        self.elastic = np.asarray(elastic, "f")
        self.ids = np.concatenate(point_to_guide)
        self.radius = np.concatenate(radii)
        self.rest = np.vstack(seeds)
        self.tmp = np.empty_like(self.rest)
        self.knots = np.vstack(lockpts).astype("f")
        self.owner = np.array(owners, "i4")
        self.ranges = range_map(ranges)
        self.free = np.vstack(data).astype("f")
        assert self.fibers[-1, 1] == len(self.ids) == len(self.rest) == len(self.radius)
        assert np.all(self.radius > 0.0) and self.ids.max() < len(self.knots)


class Hair(Bindings):
    def __init__(self, a, folder, passes=9, trace=False):
        from drape import compiled

        began = time.monotonic()
        super().__init__(a)
        self.folder = Path(folder) / "hair"
        self.folder.mkdir(parents=True, exist_ok=True)
        self.trace = trace
        self.passes = passes
        self.lib = compiled(Path(folder), "strand")
        self.summary = dict(
            frames=a.take.F,
            locks=len(self.ranges),
            guides=len(self.knots),
            strands=len(self.fibers),
            points=len(self.radius),
            iterations=passes,
        )
        self.bake()
        self.samples = []
        # Settle the bind pose first so a travelling tuft carries its local
        # contact corrections. This also protects random access / restarts.
        metrics = self.project(np.zeros_like(self.knots), 26)
        self.summary.update(rest_before=int(metrics[1]), rest_after=int(metrics[3]))
        self.rest, self.tmp = self.tmp, self.rest
        self.time = round(time.monotonic() - began, 3)
        print("GUIDES", self.tag, self.time, json.dumps(self.summary), flush=True)

    def bake(self):
        t = self.a.take
        start, R = head_frame(self.a)
        fps = t.F * 25.0 / t.output
        q = self.knots

        # Proper acceleration of each free sample. Subtract the gravity
        # of the upright drawn rest pose, which already contains sag.
        def second(p):
            v = np.diff(p, 2, axis=0) * fps**2
            return lowpass(np.concatenate([v[:1], v, v[-1:]]), 3)

        g = np.array([0.0, 0.0, -9.80665])
        linear = 0.742 * (mul(T(R), np.tile(g, (len(R), 1))) - g) - mul(T(R), second(start))
        angular = T(R) @ second(R)
        rel = linear[:, None, :] - np.einsum("fij,pj->fpi", angular, q)
        # Gentle convection and a riverside crosswind in the last shot.
        wind = t.t * 2.14 + t.index
        rel[:, :, 0] += np.sin(wind[:, None] + q[:, 1] * 9.3) * 0.209
        if t.walk:
            rel[:, :, 1] += 1.327 + 0.694 * np.sin(1.63 * wind[:, None] + q[:, 2] * 7.0)
            rel[:, :, 0] += 0.852 * np.sin(1.436 * wind[:, None])
        body = volumes(self.a).astype("f")
        self.bodies = body
        self.values = np.empty((t.F, *q.shape), "f")
        metrics = np.zeros(2, "d")
        arrays = [
            q,
            self.ranges,
            self.free,
            self.owner,
            np.ascontiguousarray(rel, "f"),
            body,
            self.values,
            metrics,
        ]
        assert all(a.flags.c_contiguous for a in arrays)
        solve = self.lib.guides
        solve.argtypes = [C.c_int] * 4 + [C.c_float] + [C.c_void_p] * len(arrays)
        solve.restype = None
        solve(t.F, len(q), len(self.ranges), body.shape[1], fps, *(v.ctypes.data for v in arrays))
        assert np.isfinite(self.values).all()
        # Dampen the sub-millimetre impulses between neighbours.
        self.values = lowpass(self.values, 1)
        travel = length(self.values) * 1000
        pulse = length(np.diff(self.values, axis=0)) * 1000
        self.summary.update(
            lock_contacts=int(metrics[0]),
            body_contacts=int(metrics[1]),
            excursion_mm=np.round(np.percentile(travel, [50, 95, 100]), 3).tolist(),
            step_mm=np.round(np.percentile(pulse, [95, 100]), 3).tolist(),
        )
        assert travel.max() < 130.0

    def sample(self, frame):
        u = float(np.clip(frame - 1.0, 0.0, len(self.values) - 1))
        f = min(int(u), len(self.values) - 2)
        return self.values[f] + np.float32(u - f) * (self.values[f + 1] - self.values[f])

    def project(self, offset, passes):
        apply = self.lib.follow
        count = np.zeros(9, "d")
        arrays = [self.rest, offset, self.ids, self.radius, self.fibers, self.elastic, self.tmp, count]
        assert all(a.flags.c_contiguous for a in arrays)
        apply.argtypes = [C.c_int] * 3 + [C.c_void_p] * len(arrays)
        apply.restype = None
        apply(len(self.tmp), len(self.fibers), passes, *(v.ctypes.data for v in arrays))
        assert np.isfinite(self.tmp).all()
        return count

    def prepare(self, frame):
        # Native contact work is independent for every hairstyle. Only
        # numpy arrays and C++ are used by the worker, never Blender data.
        t0 = time.monotonic()
        offset = self.sample(frame)
        count = self.project(offset, self.passes)
        return offset, count, t0

    def pose(self, frame, result=None):
        offset, count, t0 = result if result is not None else self.prepare(frame)
        for ob, v, ix in self.lofts:
            ob.data.vertices.foreach_set("co", (v + offset[ix]).ravel())
            ob.data.update()
        n = 0
        for obj, size in self.curves:
            obj.data.attributes["position"].data.foreach_set("vector", self.tmp[n : n + size].ravel())
            obj.data.update_tag()
            n += size
        assert n == len(self.tmp)
        row = dict(
            frame=round(float(frame), 5),
            pairs=int(count[0]),
            audit_pairs=int(count[8]),
            before=int(count[1]),
            peak_before_um=round(count[2] * 1.0e6, 3),
            after=int(count[3]),
            peak_after_um=round(count[4] * 1.0e6, 3),
            over_50um=int(count[5]),
            over_100um=int(count[6]),
            max_change_um=round(count[7] * 1.0e6, 3),
        )
        self.samples.append(row)
        if self.trace:
            print("FIBRES", self.tag, round(time.monotonic() - t0, 3), json.dumps(row), flush=True)
        return row

    def dump(self):
        dest = self.folder / (self.tag + ".json")
        dest.write_text(json.dumps(dict(setup=self.summary, frames=self.samples), indent=2) + "\n")


def followers(h):
    """A one-index special case of the four-tap garment interpolator."""
    from deform import cache, assign

    base = cache(h.tag + " | Hair guides", h.values)

    def bind(ob, ids):
        assign(ob, base, np.broadcast_to(ids[:, None], (len(ids), 4)), np.zeros((len(ids), 2)), 0)

    for ob, xyz, ids in h.lofts:
        bind(ob, ids)
    start = 0
    for ob, n in h.curves:
        ob.data.attributes["position"].data.foreach_set("vector", h.rest[start : start + n].ravel())
        ob.data.update_tag()
        bind(ob, h.ids[start : start + n])
        start += n
    assert start == len(h.rest)
