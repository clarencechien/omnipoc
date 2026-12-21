"""Offline costume and rig builder. Requires a normal Blender install."""

from pathlib import Path
import argparse, zipfile, hashlib

D = Path(__file__).resolve().parent

# This set is tested by running rigs.py --check from the extracted archive
# with the application and the production work directory out of sys.path.
MODULES = """actor armscye bones cuts eyewear face groom3 izakaya lasts needle
rigs shapes sizing studio suitroom tailor trousers viewer""".split()
FILES = ["data/fit.npz", "POSING.md"] + [m + ".py" for m in MODULES]


def make(dest, guides=None):
    sources = {p: D / p for p in FILES}
    if guides is not None:
        for key in (
            "performer.py",
            "joints.py",
            "deform.py",
            "wisp.py",
            "study/scene.py",
            "study/duet.py",
        ):
            sources[key] = D / key
        for who in ("Bob", "Pony"):
            key = who + ".npz"
            sources["study/guides/" + key] = guides / key
    for path in sources.values():
        if not path.is_file():
            raise FileNotFoundError(path)
        if dest.resolve() == path.resolve():
            raise ValueError("Choose a new ZIP file")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as arc:
        for p in sorted(sources):
            data = sources[p].read_bytes()
            hdr = zipfile.ZipInfo("kanpai-casting/" + p, (2026, 1, 1, 0, 0, 0))
            hdr.external_attr = 0o100644 << 16
            hdr.create_system = 3
            arc.writestr(hdr, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(dest) as arc:
        assert arc.testzip() is None
        assert len(arc.namelist()) == len(sources)
    print(dest, hashlib.sha256(dest.read_bytes()).hexdigest(), dest.stat().st_size)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest", type=Path)
    p.add_argument(
        "--guides", type=Path, help="Add a baked pair of portrait performances from this directory"
    )
    args = p.parse_args()
    if args.dest.suffix.lower() != ".zip":
        p.error("Choose a ZIP destination")
    make(args.dest, args.guides)
