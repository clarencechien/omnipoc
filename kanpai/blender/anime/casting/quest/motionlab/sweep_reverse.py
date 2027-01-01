"""Camera visibility for the reverse angle across the birthday cake.

The diners between the lens and the cake stay on the set. A moving hand
can cross the near plane for two frames, showing only the *inside* of a
fingertip projected onto the other side of the table. Keep the front row
out of the primary camera rays for the entire reverse. Leave the animated
geometry in reflections, secondary rays and shadows.
"""

TICKS = range(41, 109)
FRONT = ("Lead", "Junior", "Senior")
BACK = ("Bob", "Pony")
REVISION = "birthday reverse v1"


class Reverse:
    def __init__(self, actors):
        if set(actors) != set(FRONT + BACK):
            raise ValueError("Check the five diners in shot 27")
        self.mask = []
        self.fingers = []
        for who in FRONT:
            a = actors[who]
            hands = [v for k, v in a.surfaces.items() if k.startswith(("Arm.", "Nail "))]
            items = {
                ob for ob in a.rig.children_recursive if ob.type in {"MESH", "CURVES", "CURVE"}
            }
            if len(hands) != 12 or not all(o in items for o in hands):
                raise ValueError((who, "Check the foreground hand surfaces"))
            self.fingers.extend((who + tag, a.surfaces["Arm" + tag]) for tag in (".L", ".R"))
            self.mask.extend((ob, bool(ob.visible_camera)) for ob in items)
        self.visible = True

    def show(self, tick):
        visible = tick not in TICKS
        if self.visible != visible:
            for ob, initial in self.mask:
                ob.visible_camera = visible and initial
            self.visible = visible
        if any(bool(o.visible_camera) != (initial and visible) for o, initial in self.mask):
            raise ValueError("Camera visibility changed under the reverse")
        return None if visible else REVISION

    def foreground(self, scene):
        """Locate any moving arm beyond the near plane, even if off-camera.

        Sample the three upper-limb surfaces in the final dependency graph
        and save the pixel bounds of vertices inside the pinhole frustum.
        These are candidates for obstruction, not estimates of pixel area.
        """
        import bpy
        import numpy as np

        graph = bpy.context.evaluated_depsgraph_get()
        cam = scene.camera.evaluated_get(graph)
        project = cam.calc_matrix_camera(graph, x=1280, y=720) @ cam.matrix_world.inverted()
        result = {}
        for label, ob in self.fingers:
            ev = ob.evaluated_get(graph)
            m = np.array(project @ ev.matrix_world)
            v = np.empty((len(ev.data.vertices), 3), "f")
            ev.data.vertices.foreach_get("co", v.ravel())
            clip = v @ m[:, :3].T + m[:, 3]
            inside = clip[(abs(clip[:, :3]) <= clip[:, 3:]).all(axis=1)]
            if len(inside):
                xy = inside[:, :2] / inside[:, 3:]
                xy = ([1, 1] + xy * [1, -1]) * [640, 360]
                result[label] = dict(
                    vertices=len(xy),
                    bounds=np.rint([*xy.min(axis=0), *xy.max(axis=0)]).astype(int).tolist(),
                )
        return result


def ticks(shot, rows):
    verified = []
    for r in rows:
        i = r["index"]
        expected = shot == "27" and i in TICKS
        if r.get("reverse") != (REVISION if expected else None):
            raise ValueError((shot, i, "Incorrect foreground in the reverse"))
        if expected:
            verified.append(i)
    if shot == "27" and verified != list(TICKS):
        raise ValueError("Missing part of the reverse")
    return verified
