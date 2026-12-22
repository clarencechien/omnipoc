"""Prepare and verify the two performances on the final edit time line."""

import json

from isolate import LAB, PEAKS
from cut import CUT
from score import FPS, LENGTH


def read(name):
    return json.loads((LAB / name).read_bytes())


def timeline(curves):
    """Export keyed values at the real cut, without blending between people."""
    result = dict(frames=LENGTH["03"], fps=FPS, first_pony_frame=CUT, actors={})
    for who, start, end in (("Bob", 1, CUT - 1), ("Pony", CUT, LENGTH["03"])):
        track = {"first": start, "last": end}
        for mode in ("base", "takes"):
            poses = curves[who][mode]
            if len(poses) != LENGTH["03"]:
                raise ValueError("Incomplete take")
            track[mode] = {key: [p[key] for p in poses[start - 1:end]] for key in poses[0]}
        result["actors"][who] = track
    return result


def timing(controls):
    data = read("motion.json")
    n = LENGTH["03"]
    if (data["frames"], data["fps"], data["first_pony_frame"]) != (n, FPS, CUT):
        raise ValueError("Mismatched action timing")
    for who, (tick, _) in PEAKS.items():
        track = data["actors"][who]
        first, last = (1, CUT - 1) if who == "Bob" else (CUT, n)
        if (track["first"], track["last"]) != (first, last):
            raise ValueError("Wrong camera range")
        for mode in ("base", "takes"):
            at_peak = controls[who]["variants"][mode]["at_peak"]
            if set(at_peak) != set(track[mode]):
                raise ValueError("Wrong columns")
            for k, value in at_peak.items():
                series = track[mode][k]
                if len(series) != last - first + 1 or series[tick - first] != value:
                    raise ValueError("Wrong samples")
                lo, hi = (50, 100) if k == "thumb_to_index_mm" else (0, 1)
                if not all(lo <= v <= hi for v in series):
                    raise ValueError(f"Adjust graph scale for {who} {k}")
    return data
