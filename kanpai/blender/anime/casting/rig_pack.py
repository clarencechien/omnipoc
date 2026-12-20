"""Offline costume and rig builder. Requires a normal Blender install."""

from pathlib import Path
import argparse, zipfile, hashlib

D = Path(__file__).resolve().parent

# This set is tested by running rigs.py --check from the extracted archive
# with the application and the production work directory out of sys.path.
MODULES = """actor armscye bones cuts eyewear face groom3 izakaya lasts needle
rigs shapes sizing studio suitroom tailor trousers viewer""".split()
FILES = ["data/fit.npz", "POSING.md"] + [m + ".py" for m in MODULES]


def make(dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as arc:
        for p in sorted(FILES):
            data = (D / p).read_bytes()
            hdr = zipfile.ZipInfo("kanpai-casting/" + p, (2026, 1, 1, 0, 0, 0))
            hdr.external_attr = 0o100644 << 16
            hdr.create_system = 3
            arc.writestr(hdr, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(dest) as arc:
        assert arc.testzip() is None
        assert len(arc.namelist()) == len(FILES)
    print(dest, hashlib.sha256(dest.read_bytes()).hexdigest(), dest.stat().st_size)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest", type=Path)
    make(p.parse_args().dest)
