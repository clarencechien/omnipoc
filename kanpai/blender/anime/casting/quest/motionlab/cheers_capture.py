"""Extract the three evaluated deformation states of each retaken arm.

Run in Blender with -- WORK CACHE LAYERS. Each buffer uses the same rig,
skin modifier, corrective field and sleeve-independent topology as the film.
"""

import argparse
from pathlib import Path
import sys
from unittest.mock import patch

M = Path(__file__).resolve().parent
sys.path.insert(0, str(M))

from cheers_stage import performance, signature, take
import grip_capture


def capture(work, cache, out, cast):
    with performance(), patch.multiple(grip_capture, take=take, signature=signature):
        for name in cast:
            grip_capture.report_mesh(work, cache, out, name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("work", "cache", "out"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--cast", choices=grip_capture.ALL, nargs="+", default=grip_capture.ALL)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    capture(args.work, args.cache, args.out, args.cast)
