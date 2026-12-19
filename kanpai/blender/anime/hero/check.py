"""Validate the animated control cage in a saved Blender file, before subdivision."""

import bpy
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from timing import CUT, LEAD, COUNT, FPS, elapsed
from voice import SCORE


def check():
    sc = bpy.context.scene
    assert (sc.frame_start, sc.frame_end, sc.render.fps, sc.render.fps_base) == (1, COUNT, FPS, 1)
    if sc.sequence_editor:
        track = sc.sequence_editor.sequences["Toast"]
        assert (
            track.sound.packed_file
            and track.frame_start == 1
            and track.frame_final_duration == COUNT
        )
        print("Packed audio", track.sound.packed_file.size, "bytes")
    face = sc.objects["Face"]
    head = sc.objects["Head turn"]
    assert face.parent == head
    teeth = [ob for ob in sc.objects if ob.name.startswith("Incisor")]
    assert len(teeth) == 10 and all(t.parent == head and not t.animation_data for t in teeth)
    print("Hair curves", sum(len(k.data.curves) for k in head.children if k.type == "CURVES"))
    finish = face.modifiers["Finish"]
    initial = sc.frame_current
    show = finish.show_viewport
    finish.show_viewport = False
    try:
        data = np.empty((len(face.data.vertices), 3), dtype="f")
        assert data.shape[0] == 240 * 171 + 16 * (2 * 116 + 168)
        gaps = {}
        for f in range(1, COUNT + 1):
            sc.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            face.evaluated_get(dg).data.vertices.foreach_get("co", data.ravel())
            assert np.isfinite(data).all(), f

            # Last ring is the lip edge. Each of the two previous groups has 16 lid rings.
            def aperture(k, end):
                ring = data[end - k : end if end else None]
                ids = np.arange(1, k // 2)
                delta = ring[ids, 2] - ring[-ids, 2]
                assert delta.min() > -0.001, (f, k, delta.min())
                return float(delta.max())

            gaps[f] = aperture(168, 0)
            for side in (0, 1):
                lid = aperture(116, -168 * 16 - side * 116 * 16)
                if f in (9, 10, 41):
                    assert lid < 0.001, (f, lid)
                if f in (1, 14, 56):
                    assert lid > 5, (f, lid)
        assert max(gaps.values()) > 30
        checked = 0
        for start, cue, phon in SCORE[CUT]:
            if start > elapsed(COUNT) or phon != "P":
                continue
            f = 1 + LEAD + round(start * FPS)
            best = min(range(f - 1, f + 2), key=gaps.get)
            print(f"{cue} frame {best} vertical gap {gaps[best]:.4f}")
            assert gaps[best] < 0.01
            checked += 1
        assert checked == 4
    finally:
        finish.show_viewport = show
        sc.frame_set(initial)
    print("Verified", COUNT, "frames, two blinks and four bilabial closures")


if __name__ == "__main__":
    check()
