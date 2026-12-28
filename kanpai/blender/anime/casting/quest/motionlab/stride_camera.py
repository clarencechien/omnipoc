"""Riverside tracking shot. Hold the shoes in frame through the sixth transfer."""

import numpy as np


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def track(face, i, *, original=False):
    u = (i - 1) / 115
    x = face[0]
    if original:
        a = smooth((u - 0.35) / 0.61)
        shift = 49 * smooth((i - 64) / 27)
        lead = 0.308
        aim = 0.964
        lens = 39.83
    else:
        a = smooth((i - 55) / 55)
        shift = 49 * smooth((i - 62) / 26)
        lead = 0.497
        aim = 0.885
        lens = 38.15
    pos = np.array([x + 1.319 - 0.385 * u, -3.994 + 1.945 * a, 1.372 + 0.261 * u])
    target = np.array([x + lead + (0.308 - lead) * a, 0.18, aim + (1.411 - aim) * a])
    return pos, target, lens + (60.93 - lens) * a, 6.37 - 1.4 * a, shift


def project(camera, points):
    """Pixels, origin at top left. Blender horizontal fit with 36 mm sensor."""
    pos, target, lens, _, shift = camera
    forward = target - pos
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0, 0, 1])
    right /= np.linalg.norm(right)
    down = np.cross(forward, right)
    ray = points - pos
    z = ray @ forward
    if (z <= 0).any():
        raise ValueError("Projection behind tracking camera")
    return ray @ np.array([right, down]).T * (1280 * lens / 36) / z[..., None] + [640, 360 + shift]


def footprint(t, soles, n=60, *, original=False):
    """Screen-space sole envelope at the centre of the exposure."""
    xyz = np.concatenate(
        [
            soles[t.who + s] @ (t.world[:, :3, :3] @ t.R["Foot" + s]).transpose(0, 2, 1)
            + t.world_at("Foot" + s)[:, None]
            for s in (".L", ".R")
        ],
        axis=1,
    )
    faces = t.world_at("Skull", 1)
    points = np.array(
        [project(track(f, i + 1, original=original), xyz[i]) for i, f in enumerate(faces[:n])]
    )
    return dict(
        frames=n,
        cropped=(np.flatnonzero(points[:, :, 1].max(1) >= 720) + 1).tolist(),
        rightmost_px=round(float(points[:, :, 0].max()), 2),
        bottom_margin_px=round(720 - float(points[:, :, 1].max()), 2),
    )


def setup(stage, angle):
    from types import SimpleNamespace
    from unittest.mock import patch
    from location import point_camera
    from performer import keys, key_object
    from studio import lamp
    import shutter

    t = stage.t
    faces = t.world_at("Skull", 1)
    key_object(stage.case, t.case, "Grip")
    lamp(
        stage.s,
        "Light across the water",
        (-0.24, 1.04, 1.14),
        (-0.24, -0.357, 0.54),
        34.0,
        (5.98, 0.84),
        (0.385, 0.616, 1),
    )

    def expose(s, cam, actors, tick, sample):
        j = np.clip(tick - 1, 0, t.F - 1)
        lo = int(j)
        face = faces[lo] + (j - lo) * (faces[min(lo + 1, t.F - 1)] - faces[lo])
        pos, target, lens, aperture, _ = track(face, j + 1)
        point_camera(cam, pos, target, lens, aperture, face)

    view = SimpleNamespace(
        s=stage.s, cam=stage.cam, actors=stage.players.actors, F=t.F, expose=expose
    )
    # The stock shutter knows four other casting shots. This is a single take.
    with patch.dict(shutter.CUTS, {stage.s.name: [1]}):
        shutter.configure(view, angle)
    keys(
        stage.cam.data,
        "shift_y",
        [track(f, i + 1)[-1] / 1280 for i, f in enumerate(faces)],
        "Headroom",
    )


def pose(stage, i):
    import bpy

    stage.players.pose(i)
    bpy.context.view_layer.update()
    cam = stage.cam
    pos, target, lens, aperture, shift = track(stage.t.world_at("Skull", 1)[i - 1], i)
    if (
        np.linalg.norm(np.array(cam.location) - pos) > 1e-5
        or abs(cam.data.lens - lens) > 0.0001
        or abs(cam.data.dof.aperture_fstop - aperture) > 0.0001
        or abs(cam.data.shift_y * 1280 - shift) > 0.0001
        or not np.allclose(
            np.asarray(stage.case.matrix_world), stage.t.case[i - 1], atol=1e-5, rtol=0
        )
    ):
        raise ValueError(f"Camera or briefcase drift at {i}")
    return stage.players.contacts["Lead"]
