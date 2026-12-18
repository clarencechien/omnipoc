"""Run the optional Cycles filter outside Blender to isolate its TBB runtime."""

import sys
from pathlib import Path
import ctypes
import numpy as np
import oidn


def denoise(rgb, albedo, normal):
    h, w, _ = rgb.shape
    filtered = np.empty_like(rgb)
    device = oidn.NewDevice()
    oidn.CommitDevice(device)
    filter_id = oidn.NewFilter(device, "RT")
    oidn.SetSharedFilterImage(filter_id, "color", rgb, oidn.FORMAT_FLOAT3, w, h)
    oidn.SetSharedFilterImage(filter_id, "output", filtered, oidn.FORMAT_FLOAT3, w, h)
    oidn.SetSharedFilterImage(filter_id, "albedo", albedo, oidn.FORMAT_FLOAT3, w, h)
    oidn.SetSharedFilterImage(filter_id, "normal", normal, oidn.FORMAT_FLOAT3, w, h)
    # HDR radiance may exceed 1 in the linear EXR pass.
    set_bool = oidn.__lib_oidn.oidnSetFilter1b
    set_bool.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_bool]
    set_bool.restype = None
    set_bool(filter_id, b"hdr", True)
    oidn.CommitFilter(filter_id)
    oidn.ExecuteFilter(filter_id)
    error = oidn.GetDeviceError(device)
    oidn.ReleaseFilter(filter_id)
    oidn.ReleaseDevice(device)
    if error:
        raise RuntimeError(f"OIDN failed with code {error}")
    return filtered


if __name__ == "__main__":
    root = Path(sys.argv[1])
    rgb, albedo, normal = [
        np.ascontiguousarray(np.load(root / (name + ".npy")))
        for name in ("input", "Albedo", "Normal")
    ]
    np.save(root / "clean.npy", denoise(rgb, albedo, normal))
