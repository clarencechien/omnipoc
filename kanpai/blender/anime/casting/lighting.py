"""Lighting plot, separate from the editable surface and camera rigs."""

from math import pi
import bpy
import numpy as np
from studio import lamp, aim
from joints import zr
from location import label
from wisp import head_frame


def ambient(s, exposure, color):
    s.view_settings.exposure = exposure
    for n in s.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs[0].default_value = (*color, 1.0)
            n.inputs[1].default_value = 1.0


def receive(a):
    coll = bpy.data.collections.new(a.who + " | reflected light")
    children = list(a.rig.children_recursive)
    for ob in children:
        if ob.type in ("MESH", "CURVE", "CURVES", "SURFACE") and not ob.hide_render:
            coll.objects.link(ob)
    return coll


class Portrait:
    def __init__(self, s, a, mode):
        self.s = s
        self.boxes = []
        self.actor = a
        self.mode = mode
        self.position, self.orient = head_frame(a)
        self.receiver = receive(a)
        self.scale = 1.08 if a.senior or a.host else 1.0
        if mode == "11":
            self.yaw = {
                "Bob": 2.86,
                "Pony": -2.89,
                "Lead": 0.0,
                "Junior": 0.269,
                "Senior": -0.269,
                "Host": 0.66,
            }[a.who]
        elif mode == "19":
            self.yaw = 1.329 if a.who in ("Junior", "Bob") else -1.271
        elif mode == "30b":
            self.yaw = pi * 0.448
        else:
            self.yaw = {
                "Bob": 0.184,
                "Junior": 0.082,
                "Lead": 0.0,
                "Pony": -0.136,
                "Senior": -0.085,
                "Host": -0.227,
            }[a.who]
        self.rot = zr(self.yaw)
        self.origin = np.median(self.position, axis=0)
        self.origin[2] -= 0.034
        if mode in ("11", "28d"):
            # The rim grazes from the lantern side, picking out individual
            # strands. These bounce cards are linked to the actor to avoid
            # turning the walls and the whites of the other eyes orange.
            v = 0.848 if mode == "11" else 1.0
            self.box("Shōji", (0.684, -0.903, 0.573), 57.4 * v, 0.575, (1.0, 0.822, 0.607))
            self.box("Warm edge", (-0.447, 0.57, 0.234), 173.0 * v, (0.171, 0.854), (1.0, 0.518, 0.097))
            self.box("Rake", (0.572, 0.452, 0.24), 26.0 * v, (0.168, 0.79), (1.0, 0.502, 0.291))
            self.box("Bounce", (-0.571, -0.569, -0.037), 4.64, 0.874, (1.0, 0.681, 0.473))
        elif mode == "19":
            self.box("Morning", (0.664, -0.97, 0.711), 72.0, 0.751, (1.0, 0.842, 0.638))
            self.box("Glass", (-0.396, 0.586, 0.204), 103.0, (0.198, 0.821), (1.0, 0.729, 0.398))
            self.box("Display", (-0.232, -0.478, -0.178), 3.33, 0.343, (0.381, 0.627, 1.0))
        else:
            self.box("Winter", (0.811, -1.023, 0.589), 57.2, 0.591, (1.0, 0.726, 0.413))
            self.box("Ice", (-0.695, 0.214, 0.246), 103.7, (0.141, 1.01), (0.367, 0.576, 1.0))
            self.box("River", (0.36, -0.472, -0.343), 4.8, 0.571, (0.32, 0.472, 0.769))
            self.box("Gaslight", (0.328, 0.486, 0.257), 84.5, (0.228, 0.614), (1.0, 0.461, 0.12))
        self.pose(1)

    def box(self, label, offset, watts, size, color):
        scale = self.scale
        ob = lamp(
            self.s,
            label + " | " + self.actor.who,
            (0.0, 1.0, 2.0),
            (0.0, 0.0, 0.0),
            watts * scale**2,
            size,
            color,
        )
        ob.light_linking.receiver_collection = self.receiver
        self.boxes.append((ob, self.rot @ np.array(offset) * scale, watts * scale**2))

    def pose(self, frame):
        u = min(frame - 1, len(self.position) - 1.00001)
        i = int(u)
        target = self.position[i] + (self.position[i + 1] - self.position[i]) * (u - i)
        focus = self.origin + 0.244 * (target - self.origin)
        if self.mode == "30b":
            focus[0] = target[0]
            focus[1] = target[1]
        for ob, arm, energy in self.boxes:
            ob.location = focus + arm
            aim(ob, focus)
            if self.mode == "30b" and ob.name.startswith(("Winter", "Gaslight")):
                # Modulate the warm component as he passes each fixture.
                x = target[0]
                t = 0.5 + 0.5 * np.cos(2 * pi * (x + 1.0) / 3.0)
                ob.data.energy = energy * (0.458 + 0.782 * t)


def light(s, company):
    shot = s.name
    if shot in ("11", "28d"):
        ambient(s, -1.23, (0.053, 0.037, 0.102))
        for ob in s.objects:
            if ob.type != "LIGHT":
                continue
            ob.data.energy *= {
                "Window": 0.225,
                "Paper": 0.35,
                "Gold": 0.246,
                "Bar": 0.787,
                "Bounce": 0.84,
            }.get(label(ob), 0.433)
        lamp(
            s,
            "Street reflection",
            (2.12, 1.612, 2.31),
            (0.42, 0.51, 1.37),
            103.0,
            (1.3, 0.627),
            (0.257, 0.472, 1.0),
        )
        lamp(
            s,
            "Ceiling timber",
            (-1.64, -0.5, 3.61),
            (-0.722, 0.6, 0.61),
            77.0,
            1.596,
            (1.0, 0.579, 0.302),
        )
        if shot == "11":
            lamp(s, "Cove", (-1.05, -1.49, 2.324), (0.49, -1.07, 1.21), 77.0, 1.1, (1.0, 0.427, 0.139))
            lamp(
                s, "Oil", (1.47, -0.671, 2.87), (0.124, 0.034, 0.629), 72.0, 1.213, (1.0, 0.608, 0.281)
            )
    elif shot == "19":
        ambient(s, -1.058, (0.347, 0.415, 0.589))
        for ob in s.objects:
            if ob.type == "LIGHT":
                ob.data.energy *= {"Day": 1.418, "Soft": 0.627, "Rim": 1.117, "Bounce": 0.642}.get(
                    label(ob), 0.82
                )
    else:
        ambient(s, -0.806, (0.019, 0.046, 0.187))
        for ob in s.objects:
            if ob.type == "LIGHT":
                ob.data.energy *= {"Moon": 0.852, "Water": 0.374, "Walk": 1.14}.get(label(ob), 1.13)
    return [Portrait(s, a, shot) for a in company.actors.values()]
