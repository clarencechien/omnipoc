"""Map a verified selection of NVIDIA SimReady Fabric textures to sewn panels.

The texture files are unchanged. Cycles uses a dyed, art-directed Principled
translation of the maps, not a USD / OpenPBR renderer. UVs are in the 2-D
pattern chart on each side of a seam, and follow the animated garment.
"""

import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

RELEASE = "https://github.com/NVIDIA-Omniverse/PhysicalAI-SimReady-Materials/releases/download/v0.2.0/Fabric.zip"
SHA256 = "a68ca7376ed4abd6160ff7fed234cd1012bded73fd17f1588adcd34a91fe7d42"
UV = "Cut pattern"
MAPS = ("diffuse", "normal", "glossy_roughness")
TILES = {
    # tile width in metres, linear reference grey, contrast, normal gain,
    # refractive index, sheen weight, sheen roughness
    "Oxford": (0.266, 0.172, 1.78, 0.235, 1.76, 0.151, 0.61),
    "Wool_Fuzzy": (0.176, 0.388, 1.29, 0.31, 1.76, 0.195, 0.42),
    "Cotton_White": (0.303, 0.298, 2.0, 0.58, 1.46, 0.129, 0.56),
}


def maps(name):
    return MAPS + (("glossy_weight",) if name == "Cotton_White" else ())


def filename(name, channel):
    return f"Fabric_{name}_{channel}.jpg"


def extract(archive, folder):
    with archive.open("rb") as fp:
        if hashlib.file_digest(fp, "sha256").hexdigest() != SHA256:
            raise ValueError("Expected the official v0.2.0 Fabric.zip")
    folder.mkdir(exist_ok=True, parents=True)
    entries = {}
    with ZipFile(archive) as z:
        for name in TILES:
            usd = z.read("Materials/Fabric/Fabric_" + name + ".usda").decode("utf-8")
            if "geometry_normal_texture_flip_g = 0" not in usd:
                raise ValueError("Check tangent normal convention")
            for channel in maps(name):
                file = filename(name, channel)
                if "@textures/" + file + "@" not in usd:
                    raise ValueError("Missing USD texture connection " + file)
                raw = z.read("Materials/Fabric/textures/" + file)
                path = folder / file
                if path.exists():
                    if path.read_bytes() != raw:
                        raise FileExistsError(path)
                else:
                    with path.open("xb") as out:
                        out.write(raw)
                entries[file] = hashlib.sha256(raw).hexdigest()
    manifest = dict(source=RELEASE, license="MIT-0", archive_sha256=SHA256, files=entries)
    dest = folder / "fabric.json"
    content = json.dumps(manifest, indent=2) + "\n"
    if dest.exists() and dest.read_text() != content:
        raise FileExistsError(dest)
    dest.write_text(content)
    print("Fabric maps", len(entries), folder)


@lru_cache
def verified(folder):
    data = json.loads((folder / "fabric.json").read_text())
    if data["archive_sha256"] != SHA256:
        raise ValueError("Wrong material archive")
    for tile in TILES:
        for channel in maps(tile):
            file = filename(tile, channel)
            with (folder / file).open("rb") as fp:
                if hashlib.file_digest(fp, "sha256").hexdigest() != data["files"][file]:
                    raise ValueError("Texture was modified: " + file)


def design(key):
    if key.startswith(("Coat forepart", "Set sleeve")):
        return "Oxford"
    if key.startswith(("Cardigan", "Bunched sleeve")):
        return "Wool_Fuzzy"
    if key.startswith(("Shirt front", "Gathered blouse", "Lantern")):
        return "Cotton_White"
    return None


def uv_chart(panel, patterns, corners):
    """Interpolate each quad corner on the appropriate side of the darts."""
    from blocks import indices

    n, m = panel.q.shape[:2]
    if not np.array_equal(panel.surface_index.ravel(), np.arange(n * m)):
        raise ValueError("A split render mesh needs its own chart map")
    row, col = np.divmod(corners, m)
    if panel.loop:
        start = panel.seq[0]
        col = (col - start) % m + start
        # The last quad wraps back to the *next* copy of the first column.
        col = np.where((col.max(1, keepdims=True) - col) > 1, col + m, col)
    if np.max(np.ptp(col, axis=1)) != 1 or np.max(np.ptp(row, axis=1)) != 1:
        raise ValueError("Expected adjacent tailoring quads")
    result = np.full((*row.shape, 2), np.nan)
    for k, (lo, hi) in enumerate(panel.chunks):
        x = panel.seq[lo:hi]
        valid = (col.min(1) >= x[0]) & (col.max(1) <= x[-1])
        i, v = indices(panel.rows, row[valid])
        j, u = indices(x, col[valid])
        flat = patterns[panel.get(k)]
        a = (1 - u[..., None]) * flat[i, j] + u[..., None] * flat[i, j + 1]
        b = (1 - u[..., None]) * flat[i + 1, j] + u[..., None] * flat[i + 1, j + 1]
        result[valid] = a * (1 - v[..., None]) + b * v[..., None]
    if not np.isfinite(result).all():
        raise ValueError("Unmapped chart corner")
    return result * [1.0, -1.0]


def dye(original, tile, folder):
    import bpy

    mat = original.copy()
    mat.name = "SimReady | " + tile + " | " + original.name
    tree = mat.node_tree
    nodes = tree.nodes
    link = tree.links.new
    shader = next(x for x in nodes if x.type == "BSDF_PRINCIPLED")
    for v in list(nodes):
        if v.type not in ("BSDF_PRINCIPLED", "OUTPUT_MATERIAL"):
            nodes.remove(v)
    _, reference, contrast, strength, ior, sheen, softness = TILES[tile]
    mat["fabric_source"] = RELEASE
    mat["fabric_tile"] = tile
    shader.location = (280, 210)
    next(x for x in nodes if x.type == "OUTPUT_MATERIAL").location = (625, 210)

    def add(kind, loc):
        el = nodes.new("ShaderNode" + kind)
        el.location = loc
        return el

    st = add("UVMap", (-1110, 0))
    st.uv_map = UV
    images = {}
    for i, channel in enumerate(maps(tile)):
        tex = add("TexImage", (-860, 575 - 346 * i))
        tex.label = channel
        tex.image = bpy.data.images.load(str(folder / filename(tile, channel)), check_existing=True)
        if tuple(tex.image.size) != (2048, 2048):
            raise ValueError("Invalid image size")
        tex.image.colorspace_settings.name = "sRGB" if channel == "diffuse" else "Non-Color"
        link(st.outputs["UV"], tex.inputs["Vector"])
        images[channel] = tex.outputs["Color"]

    def adjust(src, gain, offset, y):
        op = add("Math", (-311, y))
        op.operation = "MULTIPLY_ADD"
        op.use_clamp = False
        link(src, op.inputs[0])
        op.inputs[1].default_value = gain
        op.inputs[2].default_value = offset
        return op.outputs[0]

    # Keep the character's established colour and use the diffuse map
    # for yarn value variation in linear light.
    value = add("RGBToBW", (-535, 572))
    link(images["diffuse"], value.inputs[0])
    gain = adjust(value.outputs[0], contrast, 1 - contrast * reference, 566)
    tint = add("VectorMath", (-74, 555))
    tint.operation = "SCALE"
    tint.inputs[0].default_value = original.diffuse_color[:3]
    link(gain, tint.inputs["Scale"])
    link(tint.outputs[0], shader.inputs["Base Color"])
    finish = shader.inputs["Roughness"]
    link(adjust(images["glossy_roughness"], 0.57, finish.default_value * 0.43 - 0.048, 64), finish)
    bump = add("NormalMap", (-332, 314))
    bump.space = "TANGENT"
    bump.uv_map = UV
    bump.inputs["Strength"].default_value = strength
    link(images["normal"], bump.inputs["Color"])
    link(bump.outputs["Normal"], shader.inputs["Normal"])
    shader.inputs["IOR"].default_value = ior
    shader.inputs["Sheen Weight"].default_value = sheen
    shader.inputs["Sheen Roughness"].default_value = softness
    if "glossy_weight" in images:
        link(adjust(images["glossy_weight"], 0.26, 0.02, -405), shader.inputs["Specular IOR Level"])
    return mat


def apply(actor, folder):
    from blocks import panels, BANK

    verified(folder)
    book = {}
    selected = {}
    with np.load(BANK, allow_pickle=False) as bank:
        for p in panels(actor):
            tile = design(p.name)
            if tile is None:
                continue
            data = p.ob.data
            if len(data.loops) != 4 * len(data.polygons) or data.uv_layers.get(UV):
                raise ValueError("Expected untextured quads for " + p.name)
            corners = np.empty(len(data.loops), np.int32)
            data.loops.foreach_get("vertex_index", corners)
            uv = uv_chart(p, bank, corners.reshape(-1, 4)) / TILES[tile][0]
            layer = data.uv_layers.new(name=UV)
            layer.data.foreach_set("uv", np.ascontiguousarray(uv.ravel(), dtype="f"))
            data.uv_layers.active = layer
            mat = data.materials[0]
            if (mat, tile) not in book:
                book[mat, tile] = dye(mat, tile, folder)
            data.materials[0] = book[mat, tile]
            data.update()
            selected[p.name] = dict(material=tile, quads=len(data.polygons))
    print("FABRIC", actor.who, json.dumps(selected), flush=True)
    return selected


def install(folder):
    from players import Troupe

    previous = Troupe.add

    def dressed(self, *args, **kwargs):
        actor = previous(self, *args, **kwargs)
        apply(actor, folder)
        return actor

    Troupe.add = dressed


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("archive", type=Path)
    p.add_argument("folder", type=Path)
    args = p.parse_args()
    extract(args.archive, args.folder)
