"""28d | CPU-only retake of the izakaya and six actor inserts.

Run inside Blender with -- prepare WORK CACHE, -- inspect WORK CACHE,
-- stage WORK CACHE MAIN or -- portraits WORK CACHE CAST. Older editions
remain callable outside this context, with independent cache signatures.
"""

from contextlib import contextmanager, ExitStack
import hashlib
from pathlib import Path
import sys
from unittest.mock import patch

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

import grip_exposure as exposure
import grip_stage as edition
import grip_tissue as tissue
import izakaya_hair as hair
import izakaya_layers as layers
from cheers_cloth import ease
import izakaya_stage as stage
import toast_detail as detail

from cheers_anatomy import Carpus, Recoil
from cheers_motion import take

original = edition.performance
base_signature = tissue.signature


def signature(t):
    h = hashlib.sha256(base_signature(t).encode())
    h.update((M / "cheers_anatomy.py").read_bytes())
    return h.hexdigest()


@contextmanager
def performance(portrait=False):
    with ExitStack() as stack:
        stack.enter_context(patch.multiple(edition, take=take))
        stack.enter_context(
            patch.multiple(tissue, take=take, signature=signature, Fibres=Carpus, Pads=Recoil)
        )
        stack.enter_context(patch.multiple(exposure, take=take, signature=signature))
        stack.enter_context(original())
        previous = stage.sources
        prior = layers.ease
        stack.enter_context(patch.object(layers, "ease", lambda a, p, x: ease(a, p, x, prior)))

        def sources():
            files = ["motion", "gesture", "cloth", "acting", "anatomy", "stage", "faces"]
            if portrait:
                files.append("portrait")
            scripts = ["cheers_" + k + ".py" for k in files] + [
                "xr-curves.json",
                "portrait.py",
            ]
            inherited = previous()
            inherited["groom3.py"] = stage.sha(M.parents[1] / "groom3.py")
            return {**inherited, **{k: stage.sha(M / k) for k in scripts}}

        stack.enter_context(patch.object(stage, "sources", sources))
        stack.enter_context(patch.object(detail, "sources", sources))
        from cheers_faces import CloseHead

        for module in (stage, hair):
            stack.enter_context(patch.object(module, "LivelyHead", CloseHead))
        if portrait:
            from cheers_portrait import roll

            stack.enter_context(patch.object(detail, "roll", roll))
        yield


def main():
    i = sys.argv.index("--") + 1
    solo = sys.argv[i : i + 1] == ["portraits"]
    if solo:
        sys.argv[i] = "hands"
        # The upstream inspector calls its second camera "overhead".
        # This production uses an opposing angle across the table.
        if "--reverse" in sys.argv[i + 1 :]:
            sys.argv[sys.argv.index("--reverse", i + 1)] = "--overhead"
    with patch.object(edition, "performance", lambda: performance(solo)):
        edition.main()


if __name__ == "__main__":
    main()
