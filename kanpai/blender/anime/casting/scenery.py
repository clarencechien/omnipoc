"""Metre-space construction kit for the restaurant and exterior.
Static details are collected by finish, so thousands of little pieces of
geometry don't become thousands of draw calls or linked modifiers.
"""

from collections import defaultdict
from math import pi, sin, cos
import bpy
import numpy as np
from shapes import geom, material, vec, col, mix, grid, ball, tube, setv, unit, smooth
from joints import zr, yr, xr
from location import label


class Parts:
    def __init__(self):
        self.segments = defaultdict(list)
        self.rot = np.eye(3)
        self.offset = np.zeros(3)

    def local(self, center=(0.0, 0.0, 0.0), rot=None):
        self.rot = np.eye(3) if rot is None else np.asarray(rot)
        self.offset = np.asarray(center)
        return self

    def add(self, finish, v, faces, color=None):
        points = np.asarray(v).reshape(-1, 3) @ self.rot.T + self.offset
        rgb = None if color is None else np.broadcast_to(color, np.shape(v)).reshape(-1, 3)
        self.segments[finish].append((points, faces, rgb))

    def panel(self, m, p, cap=True, wrap=True, color=None, flip=False):
        self.add(m, p, grid(*p.shape[:2], wrap, cap, flip), color)

    def lathe(self, m, rows, center=(0, 0, 0), n=48, cap=True, color=None):
        h, r = np.asarray(rows).T
        a = np.linspace(0, 2 * pi, n, endpoint=False)[None]
        p = vec(r[:, None] * np.cos(a), r[:, None] * np.sin(a), h[:, None])
        self.panel(m, center + p, cap, color=color)

    def oval(self, m, center, r, n=12, j=8, rot=None, color=None):
        q = ball(0, r, j, n)
        if rot is not None:
            q = q @ rot.T
        self.panel(m, center + q, color=color)

    def cord(self, m, path, r, n=8, aspect=1, axis=(0, 0, 1), color=None):
        self.panel(m, tube(np.asarray(path), r, n, axis, aspect), color=color)

    def rod(self, m, p, q, r, n=8, color=None):
        axis = np.eye(3)[np.argmin(abs(np.array(q) - p))]
        self.cord(m, [p, q], r, n, axis=axis, color=color)

    def ring(self, m, center, r, thickness, n=52, sides=7, color=None):
        a = np.linspace(0, 2 * pi, n + 1)
        path = vec(r * np.cos(a), r * np.sin(a), 0.0) + center
        self.cord(m, path, thickness, sides, color=color)

    def box(self, m, c, size, rot=None, color=None):
        corners = (
            np.array(
                [
                    [x, y, z]
                    for z in (-0.5, 0.5)
                    for x, y in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))
                ]
            )
            * size
        )
        if rot is not None:
            corners = corners @ rot.T
        self.add(
            m,
            c + corners,
            [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]],
            color,
        )

    def bake(self, name, parent=None, edge=0.0, flat=False):
        group = []
        for mat, items in self.segments.items():
            count = 0
            faces = []
            for pts, panels, c in items:
                faces.extend([list(map(lambda v: v + count, f)) for f in panels])
                count += len(pts)
            colors = None
            if items[0][2] is not None:
                colors = np.concatenate([i[2] for i in items])
            ob = geom(
                name + " | " + mat.name,
                np.concatenate([i[0] for i in items]),
                faces,
                mat,
                parent=parent,
                colors=colors,
                recalc=False,
            )
            if flat or edge:
                ob.data.polygons.foreach_set("use_smooth", np.zeros(len(faces), bool))
            if edge:
                b = ob.modifiers.new("Eased edges", "BEVEL")
                b.width = edge
                b.segments = 2
                b.harden_normals = True
            group.append(ob)
        self.segments.clear()
        return group


def paint(ob, m):
    if ob.type != "MESH":
        return
    if len(ob.material_slots):
        ob.material_slots[0].link = "OBJECT"
        ob.material_slots[0].material = m
    else:
        ob.data.materials.append(m)


def wood(name, dark, light, grain=(0.7, 61.0, 6.2), rough=0.332):
    m = material(name, light, rough, 0.295, coat=0.126)
    tree = m.node_tree
    add = tree.nodes.new
    link = tree.links.new
    shader = tree.nodes.get("Principled BSDF")
    coord = add("ShaderNodeTexCoord")
    coord.location = (-1160, 30)
    scale = add("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = grain
    scale.location = (-934, 114)
    noise = add("ShaderNodeTexNoise")
    setv(noise, Scale=1.52, Detail=4.68, Roughness=0.642, Distortion=0.284)
    noise.location = (-721, 61)
    ramp = add("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.213
    ramp.color_ramp.elements[0].color = (*col(dark), 1)
    ramp.color_ramp.elements[1].position = 0.769
    ramp.color_ramp.elements[1].color = (*col(light), 1)
    ramp.location = (-419, 403)
    relief = add("ShaderNodeBump")
    relief.location = (-325, -179)
    setv(relief, Strength=0.189, Distance=0.000213)
    link(coord.outputs["Object"], scale.inputs[0])
    link(scale.outputs[0], noise.inputs["Vector"])
    link(noise.outputs["Fac"], ramp.inputs[0])
    link(ramp.outputs[0], shader.inputs["Base Color"])
    link(noise.outputs["Fac"], relief.inputs["Height"])
    link(relief.outputs[0], shader.inputs["Normal"])
    return m


def excise(objects):
    gone = set(objects)
    if not gone:
        return
    for ob in tuple(gone):
        gone.update(ob.children_recursive)
    bpy.data.batch_remove(ids=tuple(gone))


def luminous(name, color, gain=1, paint=False):
    m = material(name, color, 0.451, 0.108, paint=paint, emit=gain)
    if paint:
        t = m.node_tree
        bs = t.nodes.get("Principled BSDF")
        t.links.new(
            next(n for n in t.nodes if n.type == "VERTEX_COLOR").outputs[0], bs.inputs["Emission Color"]
        )
    return m
