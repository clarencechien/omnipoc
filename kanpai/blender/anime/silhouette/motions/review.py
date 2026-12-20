"""Six CC0 skeletal actions, sampled in seconds and drawn on a custom 3D mannequin."""

from pathlib import Path
import sys, subprocess
import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from sample import read

D = Path(__file__).resolve().parent
W, H = 1440, 944
CW, CH = 454, 389
FPS = 30
PANELS = [
    ("drink", "抬手喝飲料"),
    ("pickup-table", "拿取桌上物品"),
    ("celebration", "慶祝"),
    ("sitting-talking", "坐著交談"),
    ("idle-talking", "站著交談"),
    ("walk-formal", "正式步行"),
]
PAPER = (235, 232, 224)
DARK = (26, 41, 53)
BLUE = (35, 103, 128)
ORANGE = (207, 94, 59)
TROUSER = (62, 85, 103)
IVORY = (236, 208, 161)
TAN = (214, 170, 117)
METAL = (90, 114, 128)
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"


def basis(v):
    z = v / max(1e-6, np.linalg.norm(v))
    a = np.array([1.0, 0, 0]) if abs(z[0]) < 0.9 else np.array([0.0, 1, 0])
    x = a - z * a.dot(z)
    x /= max(np.linalg.norm(x), 1e-7)
    return np.column_stack([x, np.cross(z, x), z])


def figure(j, angle, shift, col):
    rows = []

    def form(center, size, colour, R=np.eye(3)):
        # The fragment shader receives the linear inverse transpose for
        # every instance. X,Y,Z radii are independent on each body part.
        m = R * np.asarray(size)[None]
        rows.append(np.r_[center, m.T.ravel(), np.array(colour) / 255])

    def limb(a, b, r, colour, extend=0.025):
        form((a + b) / 2, (r, r, np.linalg.norm(a - b) * 0.5 + extend), colour, basis(b - a))

    pelvis = j["pelvis"]
    bottom = j["spine_01"]
    shoulder = (j["upperarm_l"] + j["upperarm_r"]) / 2
    ax = basis(shoulder - bottom)
    form(pelvis + [0, 0, 0.003], (0.157, 0.117, 0.122), TROUSER, ax)
    form(bottom * 0.58 + shoulder * 0.42, (0.143, 0.11, 0.204), col, ax)
    form(bottom * 0.246 + shoulder * 0.754, (0.191, 0.119, 0.177), col, ax)
    limb(shoulder, j["Head"], 0.056, TAN)
    form(j["Head"] + [0, 0, 0.049], (0.109, 0.118, 0.143), IVORY)
    for side in ("l", "r"):

        def p(k):
            return j[k + "_" + side]

        # Small ear and nose landmarks disambiguate head direction.
        ear = 1 if side == "l" else -1
        form(j["Head"] + [0.106 * ear, -0.003, 0.042], (0.013, 0.022, 0.026), TAN)
        a, b, c = p("upperarm"), p("lowerarm"), p("hand")
        form(a, (0.078, 0.078, 0.083), col)
        limb(a, b, 0.062, col)
        form(b, (0.048,) * 3, DARK)
        limb(b, c, 0.048, IVORY)
        form(c, (0.03,) * 3, TAN)
        m = p("middle_01")
        limb(c, m, 0.034, IVORY, 0.012)
        for d in ["thumb", "index", "middle", "ring", "pinky"]:
            v = [p(d + "_0" + str(i)) for i in (1, 2, 3)] + [p(d + "_04_leaf")]
            for k in range(3):
                limb(v[k], v[k + 1], 0.011 - k * 0.0008, IVORY, 0.006)
        a, b, c, t = p("thigh"), p("calf"), p("foot"), p("ball")
        limb(a, b, 0.077, TROUSER, 0.049)
        form(b, (0.054,) * 3, METAL)
        limb(b, c, 0.057, TROUSER, 0.03)
        form(c, (0.04,) * 3, METAL)
        s = t - c
        s[2] = 0
        s /= max(1.0e-6, np.linalg.norm(s))
        at = c + 0.45 * (t - c) + s * 0.027
        at[2] = t[2] + 0.029
        form(at, (0.062, 0.048, 0.136), DARK, basis(s))
    form(j["Head"] + [0, -0.116, 0.046], (0.021, 0.026, 0.021), TAN)
    theta = np.array([np.cos(angle), np.sin(angle)])
    mat = np.array([[theta[0], theta[1], 0], [-theta[1], theta[0], 0], [0, 0, 1]])
    out = np.asarray(rows, dtype="f")
    out[:, :3] = (out[:, :3] - [shift[0], shift[1], 0]) @ mat.T
    out[:, 3:12] = (out[:, 3:12].reshape(-1, 3) @ mat.T).reshape(-1, 9)
    return out


def shader(ctx):
    program = ctx.program(
        vertex_shader="""#version 330
    in vec3 v,orig,x,y,z,pigment;
    out vec3 colour,normal;
    void main() {
        mat3 frame=mat3(x,y,z);
        vec3 q=orig+frame*v;
        gl_Position=vec4(q.x*.805,(q.z-.891+q.y*.113)*.954,q.y*.27-q.z*.026,1);
        normal=transpose(inverse(frame))*v;
        colour=pigment;
    }""",
        fragment_shader="""#version 330
    in vec3 normal,colour;
    out vec4 f;
    void main(){
        vec3 n=normalize(normal),l=normalize(vec3(-.63,-.84,.91));
        float light=dot(n,l)*.5+.5;
        float rim=pow(1-abs(dot(n,normalize(vec3(0,-1,.113)))),3);
        f=vec4(colour*(.44+.65*light)+.09*pow(light,10)+rim*vec3(.1,.11,.14),1);
    }""",
    )
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 21), np.linspace(0, np.pi, 14))
    xyz = np.stack([np.cos(u) * np.sin(v), np.sin(u) * np.sin(v), np.cos(v)], -1)
    k = np.arange(u.size).reshape(u.shape)[:-1, :-1]
    indices = (k[:, :, None] + np.array([0, 21, 1, 1, 21, 22])).astype("i")
    vb = ctx.buffer(xyz.astype("f").tobytes())
    instances = ctx.buffer(reserve=15 * 4 * 80)
    va = ctx.vertex_array(
        program,
        [(vb, "3f", "v"), (instances, "3f 3f 3f 3f 3f /i", "orig", "x", "y", "z", "pigment")],
        ctx.buffer(indices.tobytes()),
    )
    return instances, va


def caption(draw, x, y, msg, size, ink, anchor="lm"):
    font = ImageFont.truetype(FONT, size, index=3)
    draw.text((x, y), msg, font=font, fill=ink, anchor=anchor)


def draw(work, poster=False):
    ctx = gl.create_standalone_context(backend="egl")
    samples, vao = shader(ctx)
    colour = ctx.renderbuffer((CW, CH), 4, samples=4)
    depth = ctx.depth_renderbuffer((CW, CH), samples=4)
    target = ctx.framebuffer([colour], depth)
    final = ctx.simple_framebuffer((CW, CH), 4)
    ctx.enable(gl.DEPTH_TEST)
    canvas = Image.new("RGB", (W, H), DARK)
    label = ImageDraw.Draw(canvas)
    caption(label, 29, 41, "乾杯   /   人偶動作參考", 33, (253, 246, 231))
    caption(
        label,
        W - 30,
        41,
        "QUATERNIUS     /     06   MOTIONS      ·      30 FPS",
        18,
        (169, 210, 216),
        "rm",
    )
    clips = []
    for i, (name, zh) in enumerate(PANELS):
        t, p = read(name)
        loc = (25 + 468 * (i % 3), 82 + 403 * (i // 3))
        x, y = loc
        label.rounded_rectangle([x, y, x + CW - 1, y + CH - 1], radius=15, fill=PAPER)
        col = ORANGE if i == 0 else BLUE
        caption(label, x + 19, y + 27, zh, 21, DARK)
        caption(label, x + CW - 17, y + 27, f"{t[-1]:.2f} s", 17, col, "rm")
        caption(label, x + 19, y + CH - 24, name.replace("-", " ").upper(), 15, col)
        clips.append((loc, col, t, {k: a[:, :3, 3] for k, a in p.items()}, p["pelvis"][0, :2, 3]))
    caption(
        label,
        26,
        H - 30,
        "原始骨架動作    /    動作片段重播，四秒後切換角度。杯子、桌椅與角色服裝未加入。",
        18,
        (183, 206, 211),
    )
    proc = None
    if not poster:
        proc = subprocess.Popen(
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
                f"{W}x{H}",
                "-r",
                str(FPS),
                "-i",
                "-",
                "-an",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-threads",
                "2",
                "-preset",
                "fast",
                "-crf",
                "19",
                "-movflags",
                "+faststart",
                str(work / "actions.mp4"),
            ],
            stdin=subprocess.PIPE,
        )
    for f in ([26] if poster else range(FPS * 8)):
        im = canvas.copy()
        for k, (loc, col, t, p, shift) in enumerate(clips):
            at = f % (FPS * 4)
            if k in (3, 4, 5):
                at %= len(t) - 1
            elif k == 1:
                at = min(at % 60, len(t) - 1)
            else:
                at = min(at, len(t) - 1)
            a = (
                [0.8, 0.74, 0.3, 0.92, 0.39, 1.03]
                if f < 120
                else [-0.81, -0.55, -0.46, -0.64, -0.83, -0.98]
            )[k]
            state = figure({j: v[at] for j, v in p.items()}, a, shift, col)
            target.use()
            target.clear(0, 0, 0, 0)
            samples.write(state.tobytes())
            vao.render(instances=len(state))
            ctx.copy_framebuffer(final, target)
            layer = Image.frombytes("RGBA", (CW, CH), final.read(components=4, alignment=1)).transpose(
                Image.Transpose.FLIP_TOP_BOTTOM
            )
            im.paste(layer, loc, layer)
            x, y = loc
            ImageDraw.Draw(im).line(
                (x + 10, y + CH - 3, x + 10 + int((CW - 21) * at / (len(t) - 1)), y + CH - 3),
                col,
                width=3,
            )
        if f == 26:
            im.save(work / "actions.jpg", quality=94)
        if proc:
            proc.stdin.write(im.tobytes())
    if proc:
        proc.stdin.close()
        assert proc.wait() == 0


if __name__ == "__main__":
    draw(Path(sys.argv[1]), "--poster" in sys.argv)
