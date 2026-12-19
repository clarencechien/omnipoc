"""Remove redundant highlight strips and roll the shirt into the tie or scarf."""

from pathlib import Path
import bpy, sys, numpy as np

D = Path(__file__).resolve().parent
sys.path[:0] = [
    str(D),
    *(str(D.parent / q) for q in ("cycles", "hero", "ensemble", "reel")),
    str(D.parent),
]
from stagecraft import name, points
from cloth720 import coords, write
from groom720 import smooth, Hair, ptr, measure
import ctypes as C, json


def detangle(s, src, dst):
    # Rest-pose relaxation can move follicles by a fraction of a millimetre.
    # Rebuild the proximity tree between batches; roots lock for animation.
    lib = C.CDLL(str(src / "contact.so"))
    hair = Hair(s.objects["Strands Lead"], lib)
    steps = np.zeros(35, "d")
    weights = np.ones_like(hair.r)
    for i in range(8):
        if i:
            hair.cache = C.c_void_p(lib.allocate(len(hair.p), ptr(hair.p), ptr(hair.r)))
        lib.update(hair.cache, ptr(hair.p), ptr(weights), len(steps), ptr(steps))
        hair.close()
    hair.o.data.attributes["position"].data.foreach_set("vector", (hair.p / hair.scale).ravel())
    hair.o.data.update_tag()
    remaining = measure(lib, hair.p, hair.r)
    (dst / (s.name + "-relaxed.json")).write_text(json.dumps(remaining))
    print("RELAXED", s.name, remaining, flush=True)


def finish(s):
    for o in s.objects:
        if name(o) == "Coiffure":
            for lock in o.parent.children_recursive:
                if name(lock) == "Tress":
                    lock.hide_render = True
                    lock.hide_set(True)
    for rig in [o for o in s.objects if o.type == "ARMATURE"]:
        who = rig.name[4:]
        parent = s.objects[who + ".Spine"]
        snow = s.name == "30b"
        if not any(name(o) == "Silk" for o in parent.children):
            continue
        for o in parent.children:
            if o.hide_render:
                continue
            if snow and name(o) == "Cashmere" and len(o.data.vertices) == 88 * 28:
                v = coords(o)
                # Roll the lower hem over the lapels. Leave the jaw zone unchanged.
                h = np.repeat(np.linspace(0, 1, 28), 88)
                lower = smooth((0.42 - h) / 0.22)
                v[:, :, :2] *= 1 + 0.085 * lower[None, :, None]
                v[:, :, 2] -= 0.016 * lower
                write(o, v)
            if name(o) == "Shirt collar":
                if snow:
                    if len(o.data.vertices) != 36 or points(o.data)[:, 2].min() > 0.32:
                        o.hide_render = True
                        o.hide_set(True)
                        continue
                    v = coords(o)
                    v[:, :9, 2] = 0.404
                    v[:, 9:18, 2] = 0.377
                    write(o, v)
                    continue
                if len(o.data.vertices) != 36:
                    continue
                v = coords(o)
                x, y, z = v.transpose(2, 0, 1)
                if z.min() < 0.32:
                    # Top of placket follows a U at the sternal notch. Keep it
                    # below both overlapping lapels instead of bridging them.
                    u = np.linspace(-1, 1, 9)
                    z[:, :9] = 0.492 + 0.003 * u**2
                    x[:, :9] *= 0.67
                    y[:, :9] = -0.117 + 0.023 * u**2
                    y[:, 9:18] += 0.005
                else:
                    u = np.linspace(0, 1, 9)
                    x[:, :9] *= 0.81 + 0.19 * u
                    z[:, :9] -= 0.004 + 0.004 * u
                    x[:, 9:18] *= 0.74 + 0.26 * u
                    y[:, 9:18] -= 0.004 * np.sin(u * np.pi)
                    z[:, 9:18] += 0.021 * (1 - u)
                    x[:, 18:27] *= 0.86 + 0.14 * u
                    z[:, 18:27] += 0.009 * (1 - u)
                    x[:, 27:] *= 1.35
                write(o, v)
            if name(o) == "Silk" and not snow:
                if len(o.data.vertices) == 112:
                    o.delta_location.z = 0.018
                    o.delta_location.y = -0.002
                elif o.data.shape_keys:
                    v = coords(o)
                    v[:, :, 2] += 0.021 * smooth((v[:, :, 2] - 0.35) / 0.04)
                    write(o, v)
    s.objects["Detail"].data.dof.aperture_fstop = 7.5
    s.frame_set(1)


if __name__ == "__main__":
    src, dst, *cuts = sys.argv[sys.argv.index("--") + 1 :]
    dst = Path(dst).resolve() / "shots"
    dst.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    for cut in cuts:
        bpy.ops.wm.open_mainfile(
            filepath=str(Path(src).resolve() / "shots" / f"{cut}.blend"), load_ui=False
        )
        finish(bpy.context.scene)
        detangle(bpy.context.scene, Path(src).resolve(), dst.parent)
        bpy.ops.wm.save_as_mainfile(filepath=str(dst / f"{cut}.blend"), compress=True)
        print("FINISHED", cut, flush=True)
