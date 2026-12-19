"""Keep OIDN and its own TBB in a separate process, reusing the device per shot."""

import sys, ctypes as C
import oidn, numpy as np


def main(w, h):
    buffers = np.empty((3, h, w, 3), "f")
    out = np.empty_like(buffers[0])
    device = oidn.NewDevice()
    oidn.CommitDevice(device)
    filt = oidn.NewFilter(device, "RT")
    for s, data in zip(["color", "albedo", "normal", "output"], [*buffers, out]):
        oidn.SetSharedFilterImage(filt, s, data, oidn.FORMAT_FLOAT3, w, h)
    option = oidn.__lib_oidn.oidnSetFilter1b
    option.argtypes = [C.c_void_p, C.c_char_p, C.c_bool]
    option.restype = None
    option(filt, b"hdr", True)
    oidn.CommitFilter(filt)
    while count := sys.stdin.buffer.readinto(buffers):
        assert count == buffers.nbytes
        oidn.ExecuteFilter(filt)
        if oidn.GetDeviceError(device):
            raise RuntimeError("OIDN")
        sys.stdout.buffer.write(out)
        sys.stdout.buffer.flush()
    oidn.ReleaseFilter(filt)
    oidn.ReleaseDevice(device)


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
