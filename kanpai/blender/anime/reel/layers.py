"""An orthographic inspection movie of the actual evaluated winter garment caches."""

from pathlib import Path
import sys, subprocess, math, argparse

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parent)]
import bpy
from paint import gl, matrix
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VERT = """#version 330
in vec3 p, normal;
uniform mat4 model;
uniform mat3 view;
uniform vec3 center;
uniform float diameter;
out vec3 N;
out float phase;
void main(){
    vec3 w=(model*vec4(p,1.)).xyz-center;
    vec3 q=view*w;
    N=normalize(view*mat3(model)*normal);
    phase=float((gl_VertexID/3)%11)/10.;
    gl_Position=vec4(q.x*2./diameter,q.y*2./diameter*.8,-q.z*.28,1.);
}"""
FRAG = """#version 330
uniform vec3 color;
uniform int mode;
in vec3 N;
in float phase;
out vec4 outColor;
void main(){
    vec3 n=normalize(N);
    if(n.z<0.) n=-n;
    vec3 c=color;
    vec3 key=normalize(vec3(-.62,.89,.42));
    float f=max(0.,dot(key,n));
    float edge=pow(1.-max(n.z,0.),2.);
    if(mode==2)c=mix(vec3(.16,.48,.53),vec3(1.,.68,.29),smoothstep(.08,1.,phase));
    c=c*(.54+.52*f)+vec3(.12,.26,.39)*edge+.21*pow(max(0.,n.y*.55+n.z*.81),9.);
    if(mode==1)c=vec3(.043,.173,.20);
    outColor=vec4(c,1.);
}"""
BG = (16, 24, 35)
SIZE = (1280, 720)


def font(sz, latin=False):
    path = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if latin
        else "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
    )
    return ImageFont.truetype(path, sz, layout_engine=ImageFont.Layout.BASIC)


def artwork():
    base = Image.new("RGB", SIZE, BG)
    pen = ImageDraw.Draw(base)
    pen.text((40, 23), "乾杯クエスト", font=font(26), fill="#faf5e7")
    pen.text((226, 36), "WINTER WALK    /    30B", font=font(14, True), fill="#83cec6")
    for i, (tag, title, sub) in enumerate(
        [
            ("01", "外層", "西裝、長褲與圍巾"),
            ("02", "內襯", "上身、左右袖管與褲管"),
            ("03", "髮流", "1,199 條導引線，髮根至髮尾"),
        ]
    ):
        x = 40 + i * 410
        pen.text((x, 590), tag, font=font(16, True), fill="#f2bf72")
        pen.text((x + 39, 578), title, font=font(25), fill="#f5f4ee")
        pen.text((x, 622), sub, font=font(17), fill="#aebfcc")
    pen.line([(40, 674), (1240, 674)], fill="#324453", width=3)
    return base


def record(sc, dest, frames):
    ctx = gl.create_standalone_context(backend="egl")
    program = ctx.program(vertex_shader=VERT, fragment_shader=FRAG)
    target = ctx.simple_framebuffer((760, 950))
    target.use()
    ctx.enable(gl.DEPTH_TEST)
    palettes = [
        {
            "Wool": (0.26, 0.42, 0.67),
            "Lapel": (0.28, 0.46, 0.72),
            "Tailoring": (0.23, 0.38, 0.63),
            "Trouser": (0.21, 0.32, 0.51),
            "Cashmere": (0.95, 0.31, 0.24),
            "Knot": (0.93, 0.23, 0.19),
            "Silk": (0.65, 0.17, 0.21),
            "Shirt collar": (0.94, 0.94, 0.89),
            "Shirt cuff": (0.95, 0.94, 0.91),
        },
        {
            "Lining Wool": (0.28, 0.78, 0.72),
            "Lining Tailoring": (0.25, 0.71, 0.61),
            "Lining Trouser": (0.2, 0.63, 0.68),
        },
        {"Combed Lead": (0.8, 0.5, 0.2)},
    ]
    groups = []
    for i, palette in enumerate(palettes):
        group = []
        for o in sc.objects["Lead"].children_recursive:
            name = o.name.split(".")[0]
            if name not in palette or (o.hide_render and i != 1):
                continue
            o.hide_set(False)
            mesh = o.data
            idx = np.empty(len(mesh.loop_triangles) * 3, "i")
            mesh.loop_triangles.foreach_get("vertices", idx)
            buf = ctx.buffer(reserve=len(mesh.vertices) * 24)
            vao = ctx.vertex_array(program, [(buf, "3f 3f", "p", "normal")], ctx.buffer(idx))
            group.append((o, buf, vao, palette[name]))
        print("Panel", i, len(group), flush=True)
        assert group
        groups.append(group)
    assert len(groups[1]) == 5
    screen = artwork()
    digits = font(16, True)
    with subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1280x720",
            "-framerate",
            "25",
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "2",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(dest),
        ],
        stdin=subprocess.PIPE,
    ) as proc:
        for f in frames:
            sc.frame_set(f)
            g = bpy.context.evaluated_depsgraph_get()
            page = screen.copy()
            for i, group in enumerate(groups):
                alpha = 0.79 + 0.24 * math.sin(2 * math.pi * f / sc.frame_end)
                if i == 2:
                    alpha += 0.31
                eye = np.array([math.cos(alpha), -math.sin(alpha), 0.14 if i < 2 else 0.47])
                eye /= np.linalg.norm(eye)
                right = np.cross([0, 0, 1], eye)
                right /= np.linalg.norm(right)
                view = np.array([right, np.cross(eye, right), eye])
                program["view"].write(matrix(view))
                center = np.array(
                    sc.objects["Salaryman" if i == 2 else "Lead"].matrix_world.translation
                )
                center[2] += 0.067 if i == 2 else 0.794
                if i < 2:
                    center -= 0.099 * right
                program["center"] = tuple(center)
                program["diameter"] = 0.483 if i == 2 else 1.408
                target.clear(0.101, 0.151, 0.209, 1.0)
                for o, buf, vao, color in group:
                    m = o.evaluated_get(g).data
                    p = np.empty((len(m.vertices), 3), "f")
                    normals = np.empty_like(p)
                    m.vertices.foreach_get("co", p.ravel())
                    m.vertex_normals.foreach_get("vector", normals.ravel())
                    buf.write(np.column_stack([p, normals]))
                    program["model"].write(matrix(o.matrix_world))
                    program["color"] = color
                    program["mode"] = 2 if i == 2 else 0
                    vao.render()
                    if i == 1:
                        program["mode"] = 1
                        ctx.depth_func = "<="
                        ctx.wireframe = True
                        vao.render()
                        ctx.wireframe = False
                        ctx.depth_func = "<"
                layer = Image.frombytes(
                    "RGB", target.size, target.read(components=3), "raw", "RGB", 0, -1
                )
                page.paste(layer.resize((380, 475), Image.Resampling.LANCZOS), (40 + 410 * i, 84))
            pen = ImageDraw.Draw(page)
            pen.text(
                (1240, 43),
                f"{f:03}  /  {sc.frame_end:03}      25 FPS",
                font=digits,
                fill="#dbeaf1",
                anchor="rm",
            )
            pen.line([(40, 674), (40 + int(1200 * f / sc.frame_end), 674)], fill="#f2bf72", width=3)
            proc.stdin.write(page.tobytes())
            if f % 25 == 0:
                print("Layers", f, flush=True)
        proc.stdin.close()
        assert proc.wait() == 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dest", type=Path)
    parser.add_argument("--frames", nargs="+", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    sc = bpy.context.scene
    record(sc, args.dest, args.frames or range(1, sc.frame_end + 1))
