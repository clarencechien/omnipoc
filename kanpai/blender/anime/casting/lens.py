"""Output-frame camera notes at 25 Hz. The four scenes retain their music edits."""

import numpy as np
from location import point_camera, camera, release_cameras
from wisp import head_frame

from timeline import CUTS, DURATIONS


def lens(scene):
    release_cameras(scene)
    for j, x in enumerate(CUTS[scene.name]):
        t = int(round(1 + (x - 1) * scene.frame_end / DURATIONS[scene.name]))
        scene.timeline_markers.new("Take " + str(j + 1), frame=t)
    return camera(scene)


def expose(scene, cam, actors, j, frame):
    shot = scene.name
    j = float(j)
    # At a cut the new composition applies for the entire exposure,
    # including the part before its central sample.
    edit = int(np.floor(j + 0.5))

    def eyes(who):
        if who not in actors:
            return np.zeros(3)
        a = actors[who]
        start, rot = head_frame(a)
        ref = start - rot[:, :, 1] * (a.head.scale * (122 if a.senior else 113))
        i = min(int(frame - 1), len(ref) - 2)
        return ref[i] + (ref[i + 1] - ref[i]) * (frame - 1 - i)

    def take(view, at, objective, fstop=3.8, focus=None, clip=0.047):
        point_camera(cam, view, at, objective, fstop, eyes(focus) if isinstance(focus, str) else focus)
        cam.data.clip_start = clip

    w = eyes("Lead")
    if shot == "11":
        if edit < 33:
            b = (j - 1) / 32
            take(
                [0.138 - 0.127 * b, -1.154 + 0.106 * b, 1.378 - 0.048 * b],
                [-0.053 + 0.045 * b, 0.664, 1.214 + 0.019 * b],
                64.413 + 0.16 * b,
                2.71,
                "Lead",
            )
        elif edit < 74:
            b = (j - 33) / 41
            take(
                [-0.424 + 0.624 * b, -3.17 + 0.376 * b, 2.181 + 0.067 * b],
                [0.0, 0.034, 1.086],
                35.85 + 0.62 * b,
                5.731,
                [0.0, 0.122, 1.073],
                1.714,
            )
        else:
            b = (j - 74) / 42
            take(
                [0.047 - 0.091 * b, 0.988 - 0.126 * b, 1.814 - 0.163 * b],
                [0, -0.458, 1.068],
                32.78 - 0.67 * b,
                2.57,
                [0.0, -0.423, 1.139],
                0.115,
            )
    elif shot == "19":
        if edit < 29:
            b = (j - 1) / 28.0
            take(
                [0.813 - 0.023 * b, -1.979 + 0.208 * b, 1.181 - 0.134 * b],
                [0.392 - 0.091 * b, -1.497, 0.779 + 0.068 * b],
                45.0 + 3.78 * b,
                8.34,
                [0.319, -1.498, 0.823],
            )
        elif edit < 54:
            b = (j - 29) / 25.0
            take(
                [0.732 - 0.111 * b, -0.412 + 0.083 * b, 1.508 + 0.067 * b],
                [-0.456, 1.008, 1.239],
                45.64 + 1.71 * b,
                5.82,
                [-0.384, 1.061, 1.274],
            )
        elif edit < 74:
            b = (j - 54) / 20.0
            take(
                [-0.663 + 0.048 * b, 0.147 - 0.091 * b, 1.34 + 0.067 * b],
                [0.847, -0.485, 1.205],
                49.83 + 2.78 * b,
                3.23,
                "Pony",
            )
        elif edit < 97:
            b = (j - 74) / 23.0
            take(
                [-0.913 + 0.146 * b, -1.886 + 0.167 * b, 1.383],
                [0.803, -1.437, 1.206],
                60.0 + 1.57 * b,
                2.81,
                "Lead",
            )
        else:
            b = (j - 97) / 19.0
            take(
                [0.281 - 0.181 * b, -3.746 - 0.132 * b, 2.198 + 0.281 * b],
                [0.018, -0.367, 0.985],
                31.6 - 0.32 * b,
                6.7,
                [0, -1, 1.121],
            )
    elif shot == "28d":
        if edit < 40 or edit >= 107:
            b = j / 146
            x = 0.113 - 0.171 * b
            take(
                [x, -4.252 + 0.131 * b, 1.342 + 0.119 * b],
                [0.062, 0.22, 0.981 + 0.012 * b],
                34.39 + 0.753 * b,
                3.64,
                [0.1, 0.171, 1.424],
            )
        elif edit < 61:
            b = (j - 40) / 21
            take(
                [-0.731 + 0.059 * b, -1.704 + 0.032 * b, 1.447 - 0.02 * b],
                [-1.261, 0.157, 1.472],
                47.61,
                3.3,
                "Bob",
            )
        elif edit < 81:
            b = (j - 61) / 20
            take(
                [0.884 + 0.044 * b, -1.687 + 0.063 * b, 1.464],
                [1.436, 0.154, 1.45],
                48.13,
                3.51,
                "Pony",
            )
        else:
            b = (j - 81) / 26
            take(
                [0.088 + 0.054 * b, -1.731 + 0.035 * b, 1.478],
                [0.084, 0.168, 1.496],
                44.196 + 0.18 * b,
                3.57,
                "Lead",
            )
    elif shot == "30b":
        a = actors["Lead"]
        start, _ = head_frame(a)
        path = np.interp(frame, np.linspace(1, a.take.F, 2), [start[0, 0], start[-1, 0]])
        if edit < 66:
            b = (j - 1) / 65
            take(
                [path - 3.168 + 1.071 * b, -2.795 - 0.143 * b, 1.176 + 0.134 * b],
                [path + 0.336, 0.343, 0.954],
                33.7 - 1.42 * b,
                3.82,
                "Lead",
            )
        elif edit < 105:
            b = (j - 66) / 39
            take(
                [path + 1.504 + 0.217 * b, -0.612 + 0.344 * b, 1.643 + 0.044 * b],
                [path + 0.093, 0.062, 1.532],
                53.0 + 4.268 * b,
                2.236,
                "Lead",
            )
        else:
            b = (j - 105) / 40
            take(
                [path - 2.667 - 1.659 * b, -2.959 - 0.554 * b, 1.353 + 0.523 * b],
                [path + 0.416, 0.617, 0.963 + 0.237 * b],
                33.92 - 1.9 * b,
                3.48,
                "Lead",
            )
    scene.camera = cam
