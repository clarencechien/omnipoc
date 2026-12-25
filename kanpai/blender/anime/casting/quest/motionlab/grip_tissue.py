"""Bake the coupled muscle and handle response after dual quaternion skinning."""

import hashlib
import json
from pathlib import Path

import bpy
import numpy as np

from actor import Actor
from deform import cache
from grip_contact import Pads, project_lines
from grip_load import PATCHES, distribute
from grip_motion import take
from grip_muscles import Fibres, MUSCLES
from handpose import sizes
from izakaya_palm import (
    attach,
    edges,
    get_coords,
    post_radius,
    put_coords,
    read,
    signature as bind_hash,
    volume,
    weights,
)
from joints import length, lowpass, smooth, unit
from performer import bake
from studio import clear


def signature(t):
    h = hashlib.sha256(bind_hash(t).encode())
    for source in ("tissue", "motion", "muscles", "contact", "load"):
        h.update(Path(__file__).with_name("grip_" + source + ".py").read_bytes())
    h.update(np.asarray(t.grip.normal, "f").tobytes())
    return h.hexdigest()


def check_keys(coords):
    from mathutils.kdtree import KDTree

    tree = KDTree(len(coords))
    for i, p in enumerate(coords):
        tree.insert(p, i)
    tree.balance()
    if min(tree.find_n(p, 2)[1][2] for p in coords) < 1.0e-5:
        raise ValueError("Ambiguous material key")


def meshes(s, ob, t, coords):
    points, normals = [], []
    for i in range(t.F):
        s.frame_set(i + 1)
        graph = bpy.context.evaluated_depsgraph_get()
        m = ob.evaluated_get(graph).data
        if not np.allclose(get_coords(m), coords, rtol=0, atol=1.0e-6):
            raise ValueError("Material order changed during bake")
        points.append(read(m) * 1000)
        normals.append(read(m, "normal"))
    return np.stack(points), np.stack(normals)


def deform(t, pads, xyz, normal, w, distal, forces):
    muscles = Fibres(t, forces)
    pose = t.props[muscles.side]
    areas, contacts, delta, profile, compression = [], [], [], [], []
    attached = []
    offsets = []
    for i, frame in enumerate(pose):
        # Pose dependent fibres deform flesh first, followed by contact
        # in post space. Store only a single total offset for playback.
        tissue = muscles.deform(i, xyz[i], normal[i], w, distal)
        R = frame[:3, :3]
        q = (xyz[i] + tissue - 1000 * frame[:3, 3]) @ R
        p = pads.pressure(q, forces.local[i])
        attached.append(q[pads.index])
        offsets.append(p - q[pads.index])
        along = (xyz[i] - muscles.wrist[i] * 1000) @ muscles.axis[i] / muscles.scale
        profile.append(
            [
                length(tissue[k]).max()
                for k in (
                    along < -15,
                    (along >= -15) & (along < 16),
                    (along >= 16) & (w[:, 0] > 0.5),
                    (along >= 16) & (w[:, 0] <= 0.5),
                )
            ]
        )
        delta.append(tissue)
    # Suppress high-frequency changes at the loaded edge, in handle space
    # only. The post itself and the joint curves remain exact. Re-project
    # every chord, then measure the new footprint for the next force fit.
    viscous = lowpass(np.stack(offsets), 3)
    for i, (base, move) in enumerate(zip(attached, viscous)):
        p = base + move
        p[:, :2] = project_lines(p[:, :2], pads.links, pads.r)
        move = p - base
        centers, area = pads.contact(p)
        contacts.append(centers)
        areas.append(area)
        compression.append([length(move[pads.groups == k]).max() for k in range(7)])
        delta[i][pads.index] += move @ pose[i, :3, :3].T
    return (
        np.stack(delta),
        np.stack(contacts),
        np.stack(areas),
        np.array(profile),
        np.array(compression),
        muscles,
    )


def oppose_pads(motion, xyz, w, distal, triangles, pose, r, drive, scale):
    """Restore the small pulp-to-pulp bearing opposite the loaded post.

    As the two pads flatten against the handle, a little of their volume
    rolls into the gap between the distal thumb and the bent index. Use a
    two-way vertex-to-face distance on the corrected pose. Keep motion
    outside the glass bearing and fade before each proximal joint.
    """
    from mathutils.bvhtree import BVHTree

    group = w.argmax(1)
    a, b = [np.flatnonzero((group == j) & (distal > 0.15)) for j in (1, 2)]
    thumb, index = [
        triangles[((group[triangles] == j) & (distal[triangles] > 0.1)).any(1)].tolist()
        for j in (1, 2)
    ]
    active = np.r_[a, b]
    contacts = []
    for i, p in enumerate(xyz + motion):
        points = p.tolist()

        def nearest(ids, faces):
            tree = BVHTree.FromPolygons(points, faces, all_triangles=True)
            distance, j, hit = min(
                (
                    (hit[3], k, hit[0])
                    for k in ids
                    if (hit := tree.find_nearest(points[k])) is not None
                ),
                key=lambda row: row[0],
            )
            return distance, p[j], np.array(hit)

        d, u, v = nearest(a, index)
        e, y, x = nearest(b, thumb)
        if e < d:
            d, u, v = e, x, y
        frame = pose[i, :3, :3]
        contacts.append(
            np.r_[d, (0.5 * (u + v) - 1000 * pose[i, :3, 3]) @ frame, unit(v - u) @ frame]
        )
    samples = lowpass(np.array(contacts), 3)
    gap = samples[:, 0]
    centre = samples[:, 1:4]
    towards = unit(samples[:, 4:7])
    desired = 0.48 - 0.25 * (0.6 * drive[:, 2] + 0.4 * drive[:, 3])
    change = lowpass(np.clip(gap - desired, 0.0, 1.55), 1)
    if np.max(gap) > 2.0:
        raise ValueError("Refit the thumb skeleton before skin contact")
    for i, frame in enumerate(pose):
        R = frame[:3, :3]
        q = (xyz[i, active] + motion[i, active] - 1000 * frame[:3, 3]) @ R
        d = length(q - centre[i])
        weight = np.exp(-((d / (7.8 * scale)) ** 2)) * smooth((distal[active] - 0.15) / 0.59)
        weight *= smooth((length(q[:, :2]) - r - 4.0) / 4.0)
        amplitude = np.where(group[active] == 1, 0.55, -0.45) * change[i] * weight
        motion[i, active] += amplitude[:, None] * (towards[i] @ R.T)
    return gap, change


def prepare(work, name, dest):
    s = clear()
    t = take(work, name)
    s.frame_end = t.F
    a = Actor(name, shot="28d").setup(["skin"])
    volume(a, t)
    bake(a, t, world=False)
    (tag,) = t.props
    ob = a.surfaces["Arm" + tag]
    pose = t.props[tag]
    # Use the same template pose for all six people; skin labels, not
    # world-space distances, carry the patches through the shot.
    s.frame_set(63)
    graph = bpy.context.evaluated_depsgraph_get()
    m = ob.evaluated_get(graph).data
    r = post_radius(a, tag, graph)
    q = (read(m) - pose[62, :3, 3]) @ pose[62, :3, :3] * 1000
    w, end = weights(ob, m)
    coords = get_coords(m)
    check_keys(coords)
    tris = np.empty((len(m.loop_triangles), 3), "i")
    m.loop_triangles.foreach_get("vertices", tris.ravel())
    pads = Pads(q, w, end, r, tris, edges(m), sizes(name))
    xyz, normal = meshes(s, ob, t, coords)
    forces = t.grip
    # Fit forces to the contact barycentres, then re-evaluate the cage.
    # Report the distance to the last (independent) load estimate.
    iterations = []
    for _ in range(6):
        motion, centers, areas, profile, push, muscles = deform(
            t, pads, xyz, normal, w, end, forces
        )
        updated = distribute(t, forces.demand, centers)
        error = float(np.max(np.abs(updated.normal - forces.normal)))
        iterations.append(round(error, 6))
        print("FIT", name, len(iterations), round(error, 5), "N", flush=True)
        if error < 0.035:
            break
        if len(iterations) < 6:
            forces = updated
    if not np.isfinite(motion).all() or error > 0.35:
        raise ValueError((name, "contact iteration failed", iterations))
    gap, change = oppose_pads(motion, xyz, w, end, tris, pose, r, muscles.act, sizes(name))
    # In post space the holding hand is stationary. Exclude the rotating
    # forearm here so a turn of the wrist isn't counted as tissue jitter.
    grip = motion[:, pads.index] @ pose[:, :3, :3]
    held = (xyz[:, pads.index] - 1000 * pose[:, None, :3, 3]) @ pose[:, :3, :3] + grip
    travel = length(np.diff(held, axis=0)).max(1)
    jitter = length(np.diff(held, 2, axis=0)).max(1)
    steps = length(np.diff(grip, axis=0)).max(1)
    accel = length(np.diff(grip, 2, axis=0)).max(1)
    index = np.flatnonzero(np.max(length(motion), axis=0) > 0.0001)
    dest.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        dest / (name + "-pads.npz"),
        coords=coords,
        ids=index,
        offsets=np.asarray(motion[:, index] * 0.001, "f"),
        signature=signature(t),
        contacts=forces.contacts,
    )
    np.savez_compressed(
        dest / (name + "-load.npz"),
        patches=PATCHES,
        labels=MUSCLES,
        radius=r,
        normal=forces.normal,
        vectors=forces.vectors,
        slip=forces.friction,
        target=forces.demand.force,
        torque=forces.demand.moment,
        contacts=forces.contacts,
        centers=centers,
        areas=areas,
        area_drive=muscles.act,
        contraction=muscles.recruit,
        lam=muscles.lam,
        expansion=muscles.expansion,
        centers_relative=muscles.center,
        skin=profile,
        push=push,
        iterations=iterations,
        mass=forces.demand.mass,
        signature=signature(t),
        thumb_gap_before=gap,
        opposition_bulge=change,
        vertex_step=travel,
        vertex_d2=jitter,
        skin_step=steps,
        skin_d2=accel,
    )
    report = dict(
        actor=name,
        vertices=len(coords),
        moved=len(index),
        radius_mm=round(r, 4),
        force_fit_N=iterations,
        min_area_mm2=areas.min(0).round(2).tolist(),
        min_N=forces.normal.min(0).round(2).tolist(),
        max_N=forces.normal.max(0).round(2).tolist(),
        tissue_mm=profile.max(0).round(3).tolist(),
        push_mm=push.max(0).round(3).tolist(),
        peak_mm=round(float(length(motion).max()), 4),
        peak_step_mm=round(float(steps.max()), 4),
        peak_d2_mm=round(float(accel.max()), 4),
    )
    print("TISSUE", json.dumps(report), flush=True)
    return report


def hands(a, t, folder):
    (tag,) = t.props
    volume(a, t)
    ob = a.surfaces["Arm" + tag]
    with np.load(Path(folder) / (t.who + "-pads.npz")) as data:
        if signature(t) != str(data["signature"]):
            raise ValueError("Rebuild coupled hand response for " + a.who)
        coords = data["coords"]
        offsets = np.zeros((t.F, len(coords), 3), "f")
        offsets[:, data["ids"]] = data["offsets"]
        t.fibres = Fibres(t, distribute(t, t.grip.demand, data["contacts"]))
    obj = cache(t.who + " | fibres, pads and shear", offsets)
    put_coords(obj.data, coords)
    attach(ob, obj)
    a.pad_source = obj
    return obj
