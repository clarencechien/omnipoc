"""Articulated cast. All parts are constructed in the same fitted bind pose."""

from pathlib import Path
from math import pi
import bpy, bmesh
from mathutils import Matrix, Vector
import numpy as np
from shapes import Model, blank, col, material, vec, sample, mix, smooth, gauss, unit
from sizing import CHART
from face import Head, DIM
from groom3 import style

D = Path(__file__).resolve().parent
from bones import DATA, bones, side


def create(name):
    data = bpy.data.armatures.new(name)
    data.display_type = "OCTAHEDRAL"
    rig = bpy.data.objects.new("Skeleton | " + name, data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    rig.show_in_front = False
    return rig


def bind(obj, rig, groups, dual=True):
    n = len(obj.data.vertices)
    if isinstance(groups, str):
        groups = {groups: 1.0}
    clean = {}
    for name, w in groups.items():
        a = np.broadcast_to(np.asarray(w).reshape(-1), (n,))
        if np.any(a > 0.0003):
            clean[name] = a
    total = sum(clean.values())
    if np.min(total) <= 0:
        raise ValueError(f"Missing weights on {obj.name}")
    # One map of vertex groups is much cheaper than editing the depsgraph
    # separately for every distinct weight in a 20k point fitted garment.
    layers = []
    for name, w in clean.items():
        if name not in rig.data.bones:
            raise KeyError(name)
        g = obj.vertex_groups.new(name=name)
        layers.append((g, np.maximum(0, w / total)))
    if len(layers) == 1:
        layers[0][0].add(list(range(n)), 1.0, "REPLACE")
    else:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        deform = bm.verts.layers.deform.verify()
        points = [v[deform] for v in bm.verts]
        for g, values in layers:
            index = g.index
            for i in np.flatnonzero(values > 1.0e-6):
                points[i][index] = float(values[i])
        bm.to_mesh(obj.data)
        bm.free()
    mod = obj.modifiers.new("Bind | " + rig.name, "ARMATURE")
    mod.object = rig
    mod.use_deform_preserve_volume = dual
    obj.modifiers.move(len(obj.modifiers) - 1, 0)
    return obj


def attach(obj, rig, bone):
    b = rig.data.bones[bone]
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone
    obj.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0.0, b.length, 0.0))).inverted()
    return obj


class Actor(Model):
    def __init__(self, who, detail=1, shot=None):
        self.who = who
        self.block = c = CHART[who]
        self.detail = detail
        self.shot = shot
        self.male = who not in ("Bob", "Pony")
        self.suit = who in ("Lead", "Junior", "Senior")
        self.senior = who == "Senior"
        self.host = who == "Host"
        self.tint = col(DIM[who][-3])
        self.skin = material(
            "Skin | " + who, self.tint, 0.472, 0.237, paint=True, sss=0.146, bump=(247, 0.091, 0.00004)
        )
        self.skin_flat = material("Skin plain | " + who, self.tint, 0.479, 0.228, sss=0.163)
        self.rig = r = create(who)
        super().__init__(r, c.unit)
        self.joints = {}
        self.parents = {}
        self.fingers = dict(zip(DATA["joints"], DATA[who + "_fingers"]))
        self.make_rig()
        self.rig["charted"] = who
        self.rig["height_m"] = c.height
        self.rig["metres_per_unit"] = self.scale
        self.rig["fitting"] = "MakeHuman hm08 CC0 / libigl constrained ARAP"
        self.proxy = None
        self.head = None
        self.ctrl = None
        self.surfaces = {}
        self.seams = []
        self.guides = []
        self.inset = {}
        self.cuts = {}
        self.pieces = {}
        self.fit = DATA[who].astype(float)

    def xyz(self, q):
        return (np.asarray(q) - self.block.ground) * self.axes

    def art(self, p):
        return np.asarray(p) / self.axes + self.block.ground

    def setup(self, parts=("skin", "clothes", "face", "groom"), *, head_type=Head):
        if "skin" in parts:
            self.body()
        if "clothes" in parts:
            from suitroom import dress

            dress(self)
        if "face" in parts:
            c = self.block
            self.anchor = blank("Head space | " + self.who, loc=self.xyz(c.head))
            attach(self.anchor, self.rig, "Skull")
            self.head = head_type(self.who, self.anchor, c.zoom * c.unit, detail=self.detail)
            self.ctrl = self.head.setup()
            if "groom" in parts:
                style(self.head)
        return self

    def add(self, name, a, b, parent=None):
        data = self.rig.data
        m = data.edit_bones.new(name)
        m.head, m.tail = map(Vector, self.xyz([a, b]))
        if parent:
            m.parent = data.edit_bones[parent]
        m.use_connect = False
        m.align_roll(
            Vector([0.0, -1.0, 0.0])
            if abs(m.vector.normalized().y) < 0.913
            else Vector([0.0, 0.0, 1.0])
        )
        self.joints[name] = np.array([a, b], float)
        self.parents[name] = parent

    def make_rig(self):
        bpy.ops.object.mode_set(mode="EDIT")
        bones(self.who, self.add)
        bpy.ops.object.mode_set(mode="OBJECT")
        for pb in self.rig.pose.bones:
            pb.rotation_mode = "QUATERNION"
        self.rig.select_set(False)

    def torso(self, q, allow_shoulder=True):
        c = self.block
        x, d, v = q.reshape(-1, 3).T
        pelvis = smooth((c.waist[2] + 19 - v) / 95)
        upper = 1 - smooth((v - c.chest[2] + 3) / (c.waist[2] - c.chest[2] + 6))
        mid = pelvis * (1 - upper)
        groups = {"Chest": upper, "Lumbar": mid, "Pelvis": 1 - pelvis}
        if allow_shoulder:
            outside = smooth((abs(x) / c.shoulder[0] - 0.26) / 0.78)
            t = (
                smooth((c.shoulder[2] + 0.64 * c.shoulder[0] - v) / (0.76 * c.shoulder[0]))
                * outside
                * upper
            )
            groups["Chest"] = upper - t
            groups["Clavicle.L"] = t * (x > 0)
            groups["Clavicle.R"] = t * (x < 0)
        return groups

    def sleeve(self, q, s, progress=None):
        c = self.block
        tag = side(s)
        if progress is None:
            v = q.reshape(-1, 3)[:, 2]
            progress = np.interp(v, [c.shoulder[2], c.elbow[2], c.wrist[2]], [0, 0.5, 1])
        u = np.asarray(progress).reshape(-1)
        shoulder = 1 - smooth((u + 0.135) / 0.331)
        elbow = smooth((u - 0.39) / 0.227)
        if self.host:
            elbow = smooth((q.reshape(-1, 3)[:, 2] - c.elbow[2] + 76) / 154)
        elif not self.suit:
            elbow = smooth((u - 0.414) / 0.164)
        # Match the distributed radius/ulna twist underneath the shirt.
        # A fully rigid twist channel at the cuff clips on pronation.
        turn = 0.55 * smooth((u - 0.591) / 0.382)
        return {
            "Clavicle" + tag: shoulder,
            "Arm" + tag: 1 - shoulder - elbow,
            "Forearm" + tag: elbow - turn,
            "Twist" + tag: turn,
        }

    def limb(self, q, s):
        tag = side(s)
        v = q.reshape(-1, 3)[:, 2]
        c = self.block
        leg = smooth((v - c.hip[2] + 78) / 144)
        low = smooth((v - c.knee[2] + 69) / 125)
        return {"Pelvis": 1 - leg, "Thigh" + tag: leg - low, "Shin" + tag: low}

    def body(self):
        c = self.block
        labels = DATA["bones"][DATA["ids"]]
        weights = DATA["weights"]
        groups = {str(key): np.where(labels == key, weights, 0).sum(1) for key in DATA["bones"]}
        q = self.fit
        faces = DATA["quads"]

        def union(prefix):
            return sum(a for k, a in groups.items() if k.split(".")[0] in prefix)

        if self.host:
            # Wide biceps need a longer blend zone on both sides of the
            # flexor crease. Repartition only the upper arm and ulna.
            for sign in (-1, 1):
                tag = side(sign)
                u, l = "Arm" + tag, "Forearm" + tag
                axis = unit((c.wrist - c.shoulder) * [sign, 1, 1])
                z = (q - c.elbow * [sign, 1, 1]) @ axis
                fraction = smooth((z + 79) / 158)
                total = groups[u] + groups[l]
                groups[l] = total * fraction
                groups[u] = total - groups[l]
        hand = union(["Finger", "Wrist", "Twist", "Forearm", "Arm"])
        calf = union(["Shin", "Thigh", "Foot"])
        # Retain a collision cage beneath each pattern. Its proxy is excluded
        # from all beauty passes. No stacked faces on the exposed areas.
        helper = material("Form | " + self.who, "6a778a", 0.68, 0.13)
        proxy = bind(
            self.mesh("Pattern form | " + self.who, q, faces.tolist(), helper, recalc=False),
            self.rig,
            groups,
        )
        proxy.hide_render = True
        proxy.display_type = "WIRE"
        proxy.hide_set(True)
        self.proxy = proxy
        x, d, v = q.T
        start = c.wrist[2] - 57 if self.suit else c.elbow[2] + (-81 if self.host else 12)
        arm = (hand > 0.52) & (v >= start)
        leg = (calf > 0.52) & (v > 680) if self.who == "Bob" else np.zeros_like(arm)
        # Compression under a close-fitting cuff. Use measured cross sections
        # of the wearer and blend out before the carpus. In particular the
        # shorter sleeves compress the forearm, never the hand or fingers.
        q = q.copy()
        if not self.suit:
            measure = {
                "Bob": [
                    (401, 100, -6, 17.36),
                    (421, 103.1, -2, 15.45),
                    (432, 105, -1, 14.69),
                    (447, 107.1, 1.42, 14.01),
                    (472, 114.7, 0.5, 13.0),
                ],
                "Pony": [
                    (386, 89.1, 3, 16.2),
                    (405, 93, 5, 15.1),
                    (414, 95.4, 6, 14.93),
                    (430, 97.5, 7.32, 13.5),
                    (442, 100, 8.01, 13.63),
                    (464, 103, 11, 13.0),
                ],
                "Host": [
                    (353, 147, -5, 35),
                    (399, 162, -1.5, 31.37),
                    (415, 170, -0.21, 30.73),
                    (437, 176, 3.4, 31.1),
                    (452, 178, 6.7, 32.7),
                    (466, 181, 7.4, 36.6),
                    (488, 185, 9, 37.6),
                ],
            }[self.who]
            xc, dc, r = sample(measure, np.clip(v, measure[0][0], measure[-1][0]))
            core = vec(xc * np.sign(x), dc, v)
            rad = q - core
            d0 = np.linalg.norm(rad, axis=1)
            fall = smooth((measure[-1][0] - v) / (34 if self.host else 23.0))
            influence = fall * arm
            target = core + unit(rad) * np.minimum(r, 0.72 * r + 0.28 * d0)[:, None]
            q = mix(q, target, influence)
        else:
            # The exposed wrist flares again just past the shirt placket.
            axis = (v - c.elbow[2]) / (c.wrist[2] - c.elbow[2])
            core = vec(
                np.sign(x) * (c.elbow[0] + axis * (c.wrist[0] - c.elbow[0])),
                c.elbow[1] + axis * (c.wrist[1] - c.elbow[1]),
                v,
            )
            rad = q - core
            influence = smooth((c.wrist[2] + 9 - v) / 26.0) * arm
            dist = np.linalg.norm(rad, axis=1)
            r = (24.27 if self.senior else 16.73) + 0.04 * (c.wrist[2] - v)
            target = core + unit(rad) * np.minimum(r, 0.193 * r + 0.807 * dist)[:, None]
            q = mix(q, target, influence)
        # Optionally keep a continuous, fitted arm under a dynamic sleeve.
        # Operate after the cuff fit so fingers and wrist keep that original cut.
        fit_arm = getattr(self, "fit_arm", None)
        if fit_arm is not None:
            arm = fit_arm(q, arm, hand, groups)
        mouth = mix(
            self.tint,
            col("f57054"),
            0.226 * gauss(v - c.wrist[2] - 0.52 * c.palm, 0.31 * c.palm) * arm
            + 0.24 * gauss(v - c.knee[2], 62) * leg
            + 0.167 * gauss(v - c.elbow[2], 38) * arm,
        )
        nail = union(["Finger"])
        color = mix(mouth, col("f5896f"), 0.17 * nail)
        for label, visible in [("Arm.L", arm & (x > 0)), ("Arm.R", arm & (x < 0)), ("Legs", leg)]:
            mask = np.all(visible[faces], 1)
            if not mask.any():
                continue
            keep, ids = np.unique(faces[mask].ravel(), return_inverse=True)
            sub = 1 if self.detail else 0
            ob = self.mesh(
                label + " | " + self.who,
                q[keep],
                ids.reshape(-1, 4).tolist(),
                self.skin,
                color[keep],
                sub,
                recalc=False,
            )
            bind(ob, self.rig, {k: w[keep] for k, w in groups.items()})
            if self.host:
                area = ob.vertex_groups.new(name="Elbow fairing")
                for j, z in enumerate(abs(v[keep] - c.elbow[2])):
                    if z < 83:
                        area.add([j], float(smooth((83 - z) / 33)), "REPLACE")
                mod = ob.modifiers.new("Flexor | roll", "CORRECTIVE_SMOOTH")
                mod.vertex_group = area.name
                mod.use_only_smooth = True
                mod.factor = 0.74
                mod.iterations = 8
                ob.modifiers.move(len(ob.modifiers) - 1, 1)
            self.surfaces[label] = ob
        if self.detail:
            self.nails(faces, groups)

    def nails(self, F, G):
        from mathutils.bvhtree import BVHTree

        q = self.fit
        skin = material(
            "Polished nail | " + self.who, "f4b797", 0.258, 0.307, paint=True, sss=0.055, coat=0.216
        )
        t = np.linspace(-pi, pi, 20, endpoint=False)[None, :]
        a = np.array([0.014, 0.26, 0.56, 0.72, 0.86, 0.959, 0.998, 0.976, 0.88, 0.39])[:, None]
        depth = np.array([0.4, 0.39, 0.36, 0.31, 0.269, 0.129, -0.127, -0.42, -0.721, -1.26])[
            :, None, None
        ]
        for name, phalanx in self.fingers.items():
            if name.split(".")[2] != "3":
                continue
            s = -1 if name.endswith(".R") else 1
            thumb = name.startswith("Finger.1.")
            i = int(name.split(".")[1])
            # Sample only the terminal phalanx. A raycast against the whole
            # palm would jump to the adjacent fingertip in a tight grip.
            f = F[G[name][F].mean(1) > 0.132]
            ids, local = np.unique(f.ravel(), return_inverse=True)
            tree = BVHTree.FromPolygons(q[ids].tolist(), local.reshape(-1, 4).tolist())
            begin, end = phalanx
            length = np.linalg.norm(end - begin)
            along = unit(end - begin)
            hint = np.array([s * 0.16, 1.0, 0.0]) if thumb else np.array([s, -0.075, 0.0])
            across = unit(np.cross(along, hint))
            normal = unit(np.cross(across, along))
            u = a * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** 0.681
            v = a * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.681
            half = self.block.palm * [0.0, 0.034, 0.0288, 0.0288, 0.0261, 0.0236][i]
            h = length * 0.299
            center = begin + along * length * 0.535
            root = center + across * u[..., None] * half + along * v[..., None] * h
            seeds = root.reshape(-1, 3) + normal * 19
            height = []
            for p in seeds:
                result, _, _, dist = tree.ray_cast(Vector(p), Vector(-normal))
                height.append(19 - dist if result is not None else np.nan)
            raw = np.asarray(height).reshape(u.shape)
            if not np.isfinite(raw).any():
                raise RuntimeError("Nail surface " + name)
            # A low-order patch draws the bed across the existing ridges.
            X = np.stack([np.ones_like(u), u, v, u * u, v * v, u * v], -1)
            ok = np.isfinite(raw)
            beta = np.linalg.lstsq(X[ok], raw[ok], rcond=None)[0]
            d = (X @ beta)[..., None] + depth
            mat = mix(col("f3ae95"), col("ffdac5"), smooth((v + 0.97) / 1.92))
            mat = mix(mat, col("ffe3cc"), 0.76 * smooth((v - 0.61) / 0.211))
            pts = root + d * normal
            ob = self.panel("Nail " + name, pts, skin, mat, caps=True, sub=1)
            bind(ob, self.rig, name)
            self.surfaces["Nail " + name] = ob
