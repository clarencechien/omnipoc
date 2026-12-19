"""Render the evaluated Blender scene using an EGL context and the film shaders."""

import os
import sys
import time
import argparse
from pathlib import Path
import bpy
from mathutils import Vector, Matrix
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "cast"),
    str(HERE.parent / "full"),
    os.environ.get("KANPAI_LIB", str(HERE / ".deps")),
]
import moderngl as gl
from PIL import Image
from portrait import SKIN
import radiance


def family(o, stage):
    name = o.name.split(".")[0]
    p = o.parent
    parent = p.name.split(".")[0] if p else ""
    mat = o.active_material
    # Mesh primitives store their original palette in their material names.
    # New materials created in Blender fall back to the viewport colour.
    if mat and mat.name.startswith("0x"):
        c = int(mat.name.split(".")[0], 16)
    elif mat:
        rgb = [round(255 * max(0, min(1, v)) ** (1 / 2.2)) for v in mat.diffuse_color[:3]]
        c = (rgb[0] << 16) + (rgb[1] << 8) + rgb[2]
    else:
        c = 0xAABBCC
    kind = 0
    if name == "Hair undercoat":
        return [0.141, 0.084, 0.068, 32]
    elif name == "Face":
        kind = 1
    elif c in SKIN.values():
        kind = 2
    elif name == "Sclera" and "optics" in o:
        kind = 19
    elif name == "Tress" and "guide_limit" in o:
        kind = 20
    elif name == "Festoon":
        kind = 23
    elif name == "Foam" or (parent == "Mug" and name == "Oval" and c == 0xFFF7CA):
        kind = 21
    elif name in ("Stud", "Rim"):
        kind = 22
    elif name == "Hair fibres":
        kind = 26
    elif name == "Coiffure":
        kind = 25
    elif name in ("Hair", "Tress", "Strand"):
        kind = 3
    elif name in ("Teeth", "Tongue", "Mouth"):
        kind = 24
    elif name in ("Sclera", "Ink", "Iris", "Mouth", "Teeth", "Tongue", "Glimmer", "Rim", "Stud"):
        kind = 4
    elif name in ("Lager", "Glass foot", "Handle"):
        kind = 5
    elif name == "Oval" and parent == "Chochin" and stage != 2:
        kind = 6
    elif name in ("Bulb", "Light", "Lamp") or c == 0xFFE19A:
        kind = 7
    elif name in ("Cherry", "Plank", "Tabletop", "Oak", "Bar", "Floor") or c in (
        0x674034,
        0x9A6142,
    ):
        kind = 8
    elif name in ("Window", "Neon") or (
        stage == 3 and c in (0xFFC764, 0xFFEAAC, 0xFDBD6C, 0xFFEAA8, 0x70B9EA)
    ):
        kind = 9
    elif name == "River":
        kind = 10
    elif name in ("Bank", "Snowbank"):
        kind = 11
    elif name.startswith("Snow"):
        kind = 12
    elif name == "Flash":
        kind = 13
    elif name in (
        "Wool",
        "Tailoring",
        "Noren",
        "Fold",
        "Knit",
        "Cashmere",
        "Trouser",
        "Lapel",
        "Shirt collar",
        "Shirt cuff",
        "Silk",
    ):
        kind = 14
    elif name == "Bottle":
        kind = 15
    elif name == "Skyline":
        kind = 16
    elif name == "Tatami":
        kind = 17
    elif name == "Paper":
        kind = 18
    return [(c >> i & 255) / 255 for i in [16, 8, 0]] + [o.get("look", kind)]


def geometry(m):
    # Store split normals once. Transforms are sampled from Blender on every frame.
    pts = np.empty((len(m.vertices), 3), "f")
    m.vertices.foreach_get("co", pts.ravel())
    if m.shape_keys:
        # Deforming surfaces in this rig are smooth. Index by vertex instead
        # of loop, avoiding duplicate uploads and split-normal evaluation.
        normals = np.empty_like(pts)
        m.vertex_normals.foreach_get("vector", normals.ravel())
        tris = np.empty(len(m.loop_triangles) * 3, "i")
        m.loop_triangles.foreach_get("vertices", tris)
        return np.column_stack((pts, normals)), tris
    normals = np.empty((len(m.loops), 3), "f")
    m.corner_normals.foreach_get("vector", normals.ravel())
    ids = np.empty(len(m.loops), "i")
    m.loops.foreach_get("vertex_index", ids)
    tris = np.empty(len(m.loop_triangles) * 3, "i")
    m.loop_triangles.foreach_get("loops", tris)
    return np.column_stack((pts[ids], normals)), tris


FULL = """#version 330
out vec2 uv;
void main(){
  uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
  gl_Position=vec4(uv*2.-1.,0.,1.);
}"""


def shader(name):
    return (HERE / name).read_text()


def matrix(m):
    return np.array(m, "f").T.copy().tobytes()


class Film:
    def __init__(self, ctx, s, w, ss):
        self.scene = s
        self.stage = {"11": 0, "28d": 1, "19": 2, "30b": 3}[s.name]
        self.objects = [
            o
            for o in s.objects
            if o.type == "MESH" and not o.hide_render and not o.get("preview_only")
        ]
        self.ctx = ctx
        self.size = (w, w * 9 // 16)
        self.internal = tuple(round(n * ss) for n in self.size)
        self.living = []
        cache = {}
        data = []
        ix = []
        count = 0
        self.attr = np.zeros((len(self.objects), 7, 4), "f")
        self.eyes = []
        for i, o in enumerate(self.objects):
            m = o.data
            if m not in cache:
                cache[m] = geometry(m)
            v, index = cache[m]
            flow = np.zeros((len(v), 3), "f")
            direction = np.zeros_like(flow)
            for field, dest in (("Groove", flow), ("Comb", direction)):
                if field not in m.attributes:
                    continue
                if m.shape_keys:
                    m.attributes[field].data.foreach_get("vector", dest.ravel())
                else:
                    values = np.empty((len(m.vertices), 3), "f")
                    m.attributes[field].data.foreach_get("vector", values.ravel())
                    ids = np.empty(len(m.loops), "i")
                    m.loops.foreach_get("vertex_index", ids)
                    dest[:] = values[ids]
            if "Vermilion" in m.attributes:
                if o.parent.parent.name == "Lead.Head":
                    flow[:, 1] = 1.0
                pigment = np.empty(len(v), "f")
                m.attributes["Vermilion"].data.foreach_get("value", pigment)
                flow[:, 0] = pigment
            if "guide_limit" in o:
                ring = np.arange(len(v))
                guide = v[:, :3].reshape(-1, 10, 3).mean(axis=1)
                direction[:] = np.repeat(np.gradient(guide, axis=0), 10, axis=0)
                angle = ring % 10 * (np.pi / 5)
                flow[:, 0] = np.cos(angle)
                flow[:, 1] = np.sin(angle)
                flow[:, 2] = (ring // 10) / (len(v) // 10 - 1)
            if "Tint" in m.attributes:
                tint = np.empty(len(v), "f")
                m.attributes["Tint"].data.foreach_get("value", tint)
                flow[:, 0] = tint
            if "optics" in o:
                flow[:, 2] = o.get("eye_size", 1.0)
                self.attr[i, 5] = o["optics"]
                gaze = next(q for q in o.parent.children if q.name.startswith("Gaze"))
                self.eyes.append((i, o.parent, gaze))
            packed = np.column_stack((v, np.full(len(v), i, "f"), flow, direction))
            if m.shape_keys:
                self.living.append((o, count, packed))
            self.attr[i, 4] = family(o, self.stage)
            data.append(packed)
            ix.append(index + count)
            count += len(v)
        self.vbo = ctx.buffer(np.vstack(data))
        self.ibo = ctx.buffer(np.concatenate(ix))
        self.attrs = ctx.texture((7, len(self.objects)), 4, dtype="f4")
        self.attrs.filter = (gl.NEAREST, gl.NEAREST)
        print(s.name, len(self.objects), "models,", count, "vertices", flush=True)
        self.depth = ctx.depth_texture((2048, 2048))
        self.depth.repeat_x = self.depth.repeat_y = False
        self.albedo = ctx.texture(self.internal, 4, dtype="f2")
        self.image = ctx.framebuffer([self.albedo], ctx.depth_renderbuffer(self.internal))
        self.tone = ctx.texture(self.internal, 4, dtype="f2")
        self.edges = ctx.framebuffer([self.tone])
        self.screen = ctx.simple_framebuffer(self.size)
        for tex in (self.albedo, self.tone):
            tex.repeat_x = tex.repeat_y = False
        vert = shader("stage.vert")
        self.ink = ctx.program(vertex_shader=vert, fragment_shader=shader("stage.frag"))
        self.mask = ctx.program(vertex_shader=vert, fragment_shader=shader("bounce.frag"))
        self.geom = ctx.vertex_array(
            self.ink,
            [(self.vbo, "3f 3f f 3f 3f", "vertex", "normal", "index", "strand", "tangent")],
            self.ibo,
        )
        self.caster = ctx.vertex_array(
            self.mask, [(self.vbo, "3f 3f f 24x", "vertex", "normal", "index")], self.ibo
        )
        self.passes = []
        for name in ["lines.frag", "finish.frag"]:
            program = ctx.program(vertex_shader=FULL, fragment_shader=shader(name))
            self.passes.append((program, ctx.vertex_array(program, [])))
        self.probes = radiance.install(ctx, self.ink, self.objects, self.attr[:, 4], self.stage)
        self.bounce = radiance.DynamicBounce(ctx, self, FULL, shader)
        self.ink["shadow"] = 1
        self.ink["scene"] = self.stage
        self.ink["models"] = self.mask["models"] = 0

    def draw(self, f, folder):
        start = time.monotonic()
        s = self.scene
        s.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        cam = s.camera
        vp = (
            cam.calc_matrix_camera(dg, x=self.size[0], y=self.size[1])
            @ cam.matrix_world.inverted()
        )
        for i, pivot, gaze in self.eyes:
            aim = gaze.location + gaze.delta_location
            self.attr[i, 6] = (aim.x, aim.z, pivot.scale.z * pivot.delta_scale.z, pivot.location.z)
        for o, offset, v in self.living:
            m = o.evaluated_get(dg).data
            pts = np.empty((len(m.vertices), 3), "f")
            m.vertices.foreach_get("co", pts.ravel())
            v[:, :3] = pts
            smooth = np.empty_like(pts)
            m.vertex_normals.foreach_get("vector", smooth.ravel())
            v[:, 3:6] = smooth
            self.vbo.write(v, offset=offset * v.strides[0])
        self.attr[:, :4, :] = np.array(
            [o.matrix_world for o in self.objects], dtype="f"
        ).transpose(0, 2, 1)
        self.attrs.write(self.attr)
        self.attrs.use(0)
        for i, texture in enumerate(self.probes):
            texture.use(2 + i)
        d = radiance.SUN[self.stage]
        sun = Vector(d).normalized()
        center = Vector((0, 0, 1))
        if self.stage == 3:
            center.x = -2.73 + 6.29 * (f - 1) / 149
        light = (-sun).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        light.translation = center
        # Orthographic key light aligned with the animation's main acting area.
        lvp = Matrix.Diagonal((0.242, 0.242, -0.103, 1)) @ light.inverted()
        self.ctx.enable_only(gl.DEPTH_TEST)
        self.shadow.use()
        self.shadow.clear()
        self.mask["vp"].write(matrix(lvp))
        self.mask["sun"] = tuple(sun)
        self.caster.render()
        self.bounce.update(lvp, center)
        self.depth.use(1)
        self.image.use()
        self.image.clear(0.065, 0.124, 0.28, 60)
        self.ink["vp"].write(matrix(vp))
        self.ink["lightvp"].write(matrix(lvp))
        self.ink["sun"] = tuple(sun)
        self.ink["eye"] = tuple(cam.matrix_world.translation)
        self.ink["tick"] = f / 25
        self.geom.render()
        self.ctx.disable(gl.DEPTH_TEST)
        for (p, quad), target, tex in zip(
            self.passes, [self.edges, self.screen], [self.albedo, self.tone]
        ):
            target.use()
            tex.use(0)
            if tex == self.tone:
                tex.build_mipmaps(max_level=6)
            if "scene" in p:
                p["scene"] = self.stage
            if "focus" in p:
                p["focus"] = (
                    cam.matrix_world.inverted()
                    @ s.objects["Rig.Lead"].matrix_world
                    @ s.objects["Rig.Lead"].pose.bones["Head"].head
                ).z * -1
            quad.render(vertices=3)
        data = self.screen.read(components=3)
        image = Image.frombytes("RGB", self.size, data, "raw", "RGB", 0, -1)
        image.save(folder / f"{f:04}.png", compress_level=1)
        print(s.name, f, round(time.monotonic() - start, 3), flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--shots", type=Path, default=HERE / "shots")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument(
        "--only", nargs="+", choices=["11", "19", "28d", "30b"], default=["11", "19", "28d", "30b"]
    )
    p.add_argument("--frames", nargs="+", type=int)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--ss", type=float, default=1.5)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.width < 128 or args.width % 32:
        p.error("--width must be a multiple of 32 and at least 128")
    if not 1 <= args.ss <= 4:
        p.error("--ss must be between 1 and 4")
    ctx = gl.create_standalone_context(backend="egl")
    for name in args.only:
        bpy.ops.wm.open_mainfile(
            filepath=str(args.shots.resolve() / f"{name}.blend"), load_ui=False
        )
        scene = bpy.context.scene
        if args.frames and not all(scene.frame_start <= f <= scene.frame_end for f in args.frames):
            p.error(f"Frame outside {name} range 1 to {scene.frame_end}")
        film = Film(ctx, scene, args.width, args.ss)
        folder = args.out / "frames" / name
        folder.mkdir(parents=True, exist_ok=True)
        for f in args.frames or range(1, scene.frame_end + 1):
            film.draw(f, folder)
        del film


if __name__ == "__main__":
    main()
