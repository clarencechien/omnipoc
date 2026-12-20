"""Seat and foot support in the same actor coordinates as the ankle IK."""

from math import atan2
import numpy as np
from scenery import Parts, label, material, wood


def at_table(s, actors):
    stools = [o for o in s.objects if label(o) == "Stool"]
    for actor in actors.values():
        t = actor.take
        if not t.seated:
            continue
        w = t.world[0]
        anchor = w[:2, 3]
        seat = min(stools, key=lambda o: np.linalg.norm(np.array(o.location[:2]) - anchor))
        stools.remove(seat)
        assert np.linalg.norm(np.array(seat.location[:2]) - anchor) < 0.175, actor.who
        seat.location.x, seat.location.y = anchor + 0.008 * w[:2, 1]
        seat.rotation_euler.z = atan2(w[1, 0], w[0, 0])


def tread(actor):
    t = actor.take
    height = getattr(t, "footrest", 0.0)
    if not height:
        return []
    w = t.world[0]
    plate = Parts().local(w[:3, 3], w[:3, :3])
    # Keep a narrow clearance under the welt at contact. The shorter
    # izakaya footrail leaves the neighbouring guest's toe box free.
    height -= 0.00008
    y = -0.389 if t.desk else -0.359
    width = 0.564 if t.desk else 0.444
    depth = 0.415 if t.desk else 0.298
    body = (
        material("Charcoal foot support", "29262c", 0.384, 0.283)
        if t.desk
        else wood("Foot support | cedar", "4e2010", "a25a2e", (4.0, 57.0, 7.0), 0.293)
    )
    top = material("Ribbed non-slip surface", "3d393e", 0.643, 0.187) if t.desk else body
    foot = material("Rubber pads", "231b18", 0.612, 0.146)
    for side in (-1, 1):
        for end in (-1, 1):
            plate.box(
                foot,
                [side * (width * 0.5 - 0.06), y + end * (depth * 0.5 - 0.057), 0.006],
                [0.061, 0.063, 0.012],
            )
    plate.box(body, [0.0, y, 0.5 * height - 0.002], [width - 0.049, depth - 0.044, height - 0.028])
    plate.box(body, [0.0, y, height - 0.01], [width, depth, 0.012])
    if t.desk:
        for i in range(-15, 16):
            plate.box(top, [0.0, y + 0.0131 * i, height - 0.002], [0.554, 0.0101, 0.004])
    else:
        for i in range(-2, 3):
            plate.box(top, [0.0, y + 0.0592 * i, height - 0.002], [width - 0.002, 0.0574, 0.004])
    return plate.bake("Foot support | " + t.shot, edge=0.00156)
