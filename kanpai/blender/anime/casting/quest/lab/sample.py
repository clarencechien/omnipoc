"""Extract posed-at-rest clothing and scalp from the actual Casting assets in Blender."""

from pathlib import Path
import sys
import bpy
import numpy as np

CAST = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(CAST)]
from actor import Actor
from shapes import grid
from studio import clear
from sizing import CHART
from roots import LOCKS


def mesh(o, space=None):
    m = o.data
    m.calc_loop_triangles()
    faces = np.empty((len(m.loop_triangles), 3), np.int32)
    m.loop_triangles.foreach_get("vertices", faces.ravel())
    v = np.empty((len(m.vertices), 3), np.float32)
    m.vertices.foreach_get("co", v.ravel())
    transform = o.matrix_world if space is None else space @ o.matrix_world
    v = v @ np.array(transform.to_3x3()).T + np.asarray(transform.translation)
    return v, faces


def merge(items):
    verts, faces, first = [], [], 0
    for x, f in items:
        verts.append(x)
        faces.append(f + first)
        first += len(x)
    return np.vstack(verts).astype("<f4"), np.vstack(faces).astype("<i4")


def patches(head, space):
    # Keep the profile and cross section of each sculpted lock. Fine wisps
    # aren't a useful volume from which to grow more hair.
    for tag, obj, shapes, tracks in head.grooms:
        if tag not in LOCKS:
            continue
        original, _ = mesh(obj, space)
        pos = 0
        for rows, cols in shapes:
            lock = original[pos : pos + rows * cols].reshape(rows, cols, 3)
            pos += rows * cols
            ids = np.linspace(0, rows - 1, 10, dtype=int)
            section = np.linspace(0, cols, 6, endpoint=False, dtype=int)
            quads = np.asarray(grid(10, 6, flip=True))
            faces = quads[:, [[0, 1, 2], [0, 2, 3]]].reshape(-1, 3)
            yield lock[ids][:, section].reshape(-1, 3), faces
        assert pos == len(original)


def sample(root, who):
    scene = clear()
    a = Actor(who).setup()
    bpy.context.view_layer.update()
    space = a.anchor.matrix_world.inverted()
    head = next(o for o in scene.objects if o.name.startswith("Face | orbital"))
    skin, skin_faces = mesh(head, space)
    groom, groom_faces = merge(patches(a.head, space))
    clothes, cloth_faces = merge(
        mesh(o)
        for o in scene.objects
        if o.type == "MESH"
        and o.parent == a.rig
        and not o.hide_render
        and len(o.data.vertices) > 60
    )
    root.mkdir(parents=True, exist_ok=True)
    np.savez(
        root / "body.npz",
        x=clothes,
        f=cloth_faces,
        head=skin,
        faces=skin_faces,
        hair=groom,
        hair_faces=groom_faces,
    )
    for name, data in (
        ("face", skin),
        ("skin", skin_faces),
        ("hair", groom),
        ("locks", groom_faces),
    ):
        data.astype("<f4" if data.dtype.kind == "f" else "<i4").tofile(root / (name + ".bin"))
    print("SAMPLED", who, len(clothes), len(skin), len(groom), flush=True)


if __name__ == "__main__":
    work, *actors = sys.argv[sys.argv.index("--") + 1 :]
    for name in actors or CHART:
        sample(Path(work) / name, name)
