"""A/B camera for the welcome gesture. The 36-shot conform never imports this file."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import bpy
import numpy as np

D = Path(__file__).resolve().parent
CAST = D.parents[1]
sys.path[:0] = [str(d) for d in (D, D.parent, CAST, CAST / "study")]
from actor import Actor
from art import dress
from dining import welcome
from drape import costume
from fingers import fit
from joints import T, zr, length
from location import camera, load, release_cameras, point_camera
from performer import bake, check
from players import Troupe, sweep, pulse, ortho, cross
from score import LENGTH, BOUNDS
from spool import digest
from studio import shoot
from wisp import Hair
import field
import roots


OPTIONS = ("humanoit", "laugh", "charbaby", "mesh2hair", "handcraft")


def components(base, only):
    if base and only:
        raise ValueError("A reference cannot include an isolated control")
    if only and only not in OPTIONS:
        raise ValueError(only)
    return () if base else (only,) if only else OPTIONS


def layer(t, folder, enabled=OPTIONS):
    info = {}
    if "humanoit" in enabled or "laugh" in enabled:
        info.update(expression(t, folder, "humanoit" in enabled, "laugh" in enabled))
    if "handcraft" in enabled:
        info.update(gesture(t, folder))
    return info


def expression(t, folder, use_clock, use_laugh):
    # Authorial gaze and expression remain dominant during the gesture.
    # Give each reaction its own beat, away from the cut at 49. Time the
    # eyelids independently of the saccades, just as in the upstream clock.
    index = np.arange(1, t.F + 1)
    if t.who == "Bob":
        beat = np.interp(index, [1, 31, 36, 40, 46, 102], [1, 42, 47, 48, 54, 110])
        laugh = pulse(index, 29, 36, 41, 49)
    else:
        beat = np.interp(index, [1, 51, 59, 63, 70, 102], [1, 44, 52, 54, 61, 93])
        laugh = pulse(index, 51, 59, 64, 74)
    if use_clock:
        eyes = np.array(json.loads((folder / t.who / "eyes.json").read_bytes()))
        x, y = eyes[: t.F, :2].T
        blink, squeeze = [np.interp(beat, np.arange(1, len(eyes) + 1), v) for v in eyes[:, 2:4].T]
    else:
        x = y = blink = squeeze = np.zeros(t.F)
    if not use_laugh:
        laugh = np.zeros(t.F)
    ctrl = t.controls
    opening = (1.0 - ctrl["blink"]) * (1.0 - blink)
    t.acting(
        blink=1.0 - opening,
        wide=ctrl["wide"] * (1.0 - blink),
        cheek=ctrl["cheek"] + (1.0 - ctrl["cheek"]) * (0.12 * squeeze + 0.72 * laugh),
        smile=ctrl["smile"] + (1.0 - ctrl["smile"]) * 0.67 * laugh,
        jaw=ctrl["jaw"] + (1.0 - ctrl["jaw"]) * 0.48 * laugh,
        brows=ctrl["brows"] - 0.15 * laugh,
        look_x=ctrl["look_x"] + 0.56 * opening * x,
        look_up=ctrl["look_up"] + 0.52 * opening * (y - 0.055 * blink),
    )
    return dict(added_blink=int(blink.argmax()) + 1 if use_clock else None)


def gesture(t, folder):
    tag, side, first = (".R", "r", 2) if t.who == "Bob" else (".L", "l", 30)
    if tag not in t.free_hands or tag in t.props:
        raise ValueError("Keep IK / contact on occupied hands")
    data = np.load(folder / "hands" / "Wave.npz", allow_pickle=False)[side]
    start = np.arange(t.F) - first
    hand = fit(t.who, side, data[start.clip(0, len(data) - 1)].astype(float))
    keys = hand.rotations()
    weight = sweep(start, 0.0, 9.0) * (1.0 - sweep(start, len(data) - 12, len(data) - 1))
    wrist = "Wrist" + tag
    old = t.at(wrist).copy()
    for k, r in keys.items():
        if k == wrist:
            continue
        proposed = t.R[wrist] @ T(keys[wrist]) @ r
        t.place(k, ortho(cross(t.R[k], proposed, 0.91 * weight)))
    assert np.allclose(old, t.at(wrist))
    return dict(
        action="Wave",
        side=side,
        wrist_delta_mm=float(length(old - t.at(wrist)).max() * 1000),
    )


class Audition:
    def __init__(self, work, study, name, base, draft, only=None):
        self.name = name
        self.s = s = load("11")
        self.shot = "03"
        s.frame_end = LENGTH[self.shot]
        release_cameras(s)
        self.old = set(s.objects)
        self.cam = camera(s, "Welcome / portrait")
        self.players = Troupe(s, study, draft)
        self.actors = self.players.actors
        actor = Actor(name, detail=1.0, shot=self.shot).setup()
        bpy.context.view_layer.update()
        t = welcome(work, self.shot, name)
        enabled = components(base, only)
        self.metrics = dict(actor=name, base=base, draft=draft, only=only)
        self.metrics.update(layer(t, study, enabled))
        root = study / name
        if "charbaby" in enabled:
            fit_report = json.loads((root / "fit.json").read_bytes())
            results = fit_report["upper_body_iou"]
            if all(b >= a for a, b in results.values()):
                self.metrics["shift_mm"] = round(1000 * field.apply(actor, root / "field.npz"), 4)
        if "mesh2hair" in enabled:
            self.metrics["additional_strands"] = roots.attach(actor, root)
        t.audit()
        bake(actor, t, props=False)
        if not draft:
            costume(s, actor, study)
            self.players.hair.append(Hair(actor, study))
        check(s, actor, [1, 18, 36, 55, 68, 92, 102])
        self.metrics["rig"] = t.diagnostics
        self.actors[name] = actor
        self.new = set(s.objects) - self.old
        self.art = dress(s, self)
        sign = 1 if name == "Bob" else -1
        for light in self.art.rims:
            for box, arm, energy in light.boxes:
                arm[:] = zr(sign * 0.46 - light.yaw) @ arm * 0.957
                box.data.energy = energy * 0.812
        s.cycles.diffuse_bounces = 2
        s.cycles.max_bounces = 5
        s.cycles.seed = 1976
        s["glow"] = 0.968
        if draft:
            s.render.use_simplify = True
            s.render.simplify_subdivision_render = 1

    def at(self, index):
        self.players.pose(index)
        self.art.pose(index, index)
        pos, target, lens = framing(self.name, index)
        t = self.actors[self.name].take
        focus = t.world_at("Skull", 1)[index - 1] + [0.0, -0.096, 0.0]
        point_camera(self.cam, pos, target, lens, 7.8, focus)


def framing(name, index):
    # Open a clear strip of background between the hand and the eye.
    # Follow the first turn, then settle just inside the listener's mark.
    bob = name == "Bob"
    sign = 1.0 if bob else -1.0
    u = (index - 1) / 101
    ease = sweep(u, 0.05, 0.44)
    face = 1.14 if bob else 1.19
    x = 0.495 - 0.425 * ease if bob else -0.065 - 0.065 * u
    aim = 0.721 + 0.086 * ease if bob else 0.784
    return (
        (sign * x, -2.433 + 0.05 * u, face + 0.155),
        (-sign * aim, -0.756, face - 0.038),
        56.0 + 1.2 * u,
    )


def fingerprint(args):
    """Keep the two variants and the derived, actor-specific data separate."""
    src = [D / f for f in ("audition.py", "field.py", "roots.py", "fingers.py")]
    src.append(D.parent / "dining.py")
    if not args.base:
        src.extend(
            args.study / args.who / f for f in ("eyes.json", "field.npz", "links.npz", "fit.json")
        )
        src.append(args.study / "hands" / "Wave.npz")
    parts = [args.who, str(args.base), str(args.draft), str(args.width), str(args.samples)]
    parts += list(components(args.base, args.only))
    parts += [digest(p) for p in src]
    return hashlib.sha256(" ".join(parts).encode()).hexdigest()


def run(args):
    folder = args.out
    folder.mkdir(exist_ok=True, parents=True)
    variant = fingerprint(args)
    indices = args.frames or (
        range(args.span[0], args.span[1] + 1) if args.span else range(1, LENGTH["03"] + 1)
    )
    if len(set(indices)) != len(indices):
        raise ValueError("Duplicate frame request")
    keep = {}
    for i in indices:
        file = folder / f"{i:04d}.png"
        side = file.with_suffix(".json")
        if not (file.exists() or side.exists()):
            continue
        if not args.resume or not file.is_file() or not side.is_file():
            raise FileExistsError(f"Use a fresh folder or --resume for verified pairs: {file}")
        data = json.loads(side.read_bytes())
        if data.get("variant") != variant or data["index"] != i or digest(file) != data["sha256"]:
            raise ValueError(f"Previous render or model differs: {file}")
        keep[i] = data
    if len(keep) == len(indices):
        print("Verified", len(keep), "previous frames")
        return
    scene = Audition(args.work, args.study, args.who, args.base, args.draft, args.only)
    scene.s.cycles.samples = args.samples
    try:
        record = []
        for i in indices:
            if i in keep:
                record.append(keep[i])
                continue
            now = time.monotonic()
            scene.at(i)
            bpy.context.view_layer.update()
            file = folder / f"{i:04d}.png"
            shoot(scene.s, file, args.width, args.width * 9 // 16, denoise=True)
            stats = dict(
                shot="03",
                index=i,
                master=BOUNDS["03"][0] + i,
                actor=args.who,
                variant=variant,
                base=args.base,
                only=args.only,
                draft=args.draft,
                width=args.width,
                spp=args.samples,
                bytes=file.stat().st_size,
                sha256=digest(file),
                device="cpu",
                seconds=round(time.monotonic() - now, 3),
                hair=scene.players.contacts,
            )
            file.with_suffix(".json").write_text(json.dumps(stats) + "\n")
            record.append(stats)
            print("AUDITION", json.dumps(stats), flush=True)
        data = dict(**scene.metrics, frames=record, samples=args.samples, width=args.width)
        (folder / "study.json").write_text(json.dumps(data, indent=2) + "\n")
    finally:
        scene.players.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("study", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--who", choices=("Bob", "Pony"), default="Bob")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--frames", type=int, nargs="+")
    group.add_argument("--span", type=int, nargs=2, metavar=("FIRST", "LAST"))
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--base", action="store_true")
    mode.add_argument("--only", choices=OPTIONS, help="Diagnostic stills with a single change")
    p.add_argument("--resume", action="store_true", help="Check and keep matching complete pairs")
    p.add_argument("--draft", action="store_true")
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--width", type=int, default=1280)
    opt = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if (
        opt.width < 16
        or opt.width % 16
        or opt.samples < 1
        or (opt.span and not 1 <= opt.span[0] <= opt.span[1] <= LENGTH["03"])
        or any(i < 1 or i > LENGTH["03"] for i in opt.frames or [])
    ):
        p.error("Choose a multiple of 16 and frames 1 through 102")
    run(opt)
