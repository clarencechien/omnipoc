"""Filter linear RGB with the matching Cycles albedo and normal buffers.

Use a separate system Python process. The pip wheel and Blender can link to
different versions of TBB. Only raw float arrays cross that boundary.
"""

from pathlib import Path
import sys, ctypes
import numpy as np
import oidn


def recover(folder):
    data = {
        k: np.ascontiguousarray(np.load(folder / (k + ".npy")), dtype=np.float32)
        for k in ["color", "albedo", "normal"]
    }
    h, w, _ = data["color"].shape
    assert all(a.shape == (h, w, 3) and np.isfinite(a).all() for a in data.values())
    data["output"] = np.empty((h, w, 3), "f")
    device = oidn.NewDevice()
    oidn.CommitDevice(device)
    f = oidn.NewFilter(device, "RT")
    for name, array in data.items():
        oidn.SetSharedFilterImage(f, name, array, oidn.FORMAT_FLOAT3, w, h)
    flag = oidn.__lib_oidn.oidnSetFilter1b
    flag.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_bool]
    flag.restype = None
    flag(f, b"hdr", True)
    # The guide passes still have noise from defocus and indirect rays.
    flag(f, b"cleanAux", False)
    oidn.CommitFilter(f)
    oidn.ExecuteFilter(f)
    error = oidn.GetDeviceError(device)
    oidn.ReleaseFilter(f)
    oidn.ReleaseDevice(device)
    if error:
        raise RuntimeError(f"Open Image Denoise returned {error}")
    np.save(folder / "clean.npy", data["output"])


if __name__ == "__main__":
    recover(Path(sys.argv[1]))
