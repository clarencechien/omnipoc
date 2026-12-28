"""Export the six drawing-derived rest charts and compare a neutral GLB locally.

Read transforms and joint lists only. Do not load buffers, images, links or animation.
A default pose is not proof that a file is neutral. Export an Animation rig first.
"""

import argparse
import csv
import json
import math
from pathlib import Path
import struct
import sys

import numpy as np

CASTING = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(CASTING), str(CASTING / "study")]
from sizing import CHART

PEOPLE = dict(
    Pony="馬尾同事",
    Bob="短髮同事",
    Lead="男主角",
    Junior="年輕同事",
    Senior="資深同事",
    Host="店主",
)
JOINTS = ("Arm", "Forearm", "Wrist", "Thigh", "Shin", "Foot")
ALIASES = dict(zip(JOINTS, ("upperarm", "lowerarm", "hand", "thigh", "calf", "foot")))
CENTRES = ("肩關節間距", "髖關節間距")
SEGMENTS = ("上臂", "前臂", "大腿", "小腿")
TARGETS = (
    "設定身高",
    "眼睛離地",
    "頭頂到下巴",
    "肩關節離地",
    "手腕離地",
    "髖關節離地",
    "膝蓋離地",
    "踝關節離地",
)


def reference(name):
    c = CHART[name]
    points = {}
    for sign, side in ((1, "L"), (-1, "R")):
        for key, x in zip(
            JOINTS, (c.shoulder, c.elbow, c.wrist, c.hip, c.knee, c.ankle), strict=True
        ):
            points[key + "." + side] = (x * [sign, 1, 1] - c.ground) * c.unit * [1, -1, -1]
    chart = [c.height, (c.floor - c.eye) * c.unit, (c.chin - c.crown) * c.unit]
    chart.extend(points[k + ".L"][2] for k in ("Arm", "Wrist", "Thigh", "Shin", "Foot"))
    return points, np.asarray(chart) * 100


def spans(points):
    def length(a, b):
        value = float(np.linalg.norm(points[a] - points[b])) * 100.0
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"Check the joint positions of {a} and {b}")
        return value

    out = {k: length(n + ".L", n + ".R") for k, n in zip(CENTRES, ("Arm", "Thigh"))}
    for side in ("L", "R"):
        for label, i in zip(SEGMENTS, (0, 1, 3, 4), strict=True):
            out[label + "." + side] = length(JOINTS[i] + "." + side, JOINTS[i + 1] + "." + side)
    return out


def write_csv(dest, rows):
    with dest.open("w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)


def sheet(dest):
    cols = (*TARGETS, *CENTRES, *SEGMENTS)
    rows = [["角色", "代號", *(k + " (cm)" for k in cols)]]
    for code, who in PEOPLE.items():
        pts, heights = reference(code)
        d = spans(pts)
        values = [*heights, *(d[k] for k in CENTRES), *(d[k + ".L"] for k in SEGMENTS)]
        rows.append([who, code, *(f"{v:.2f}" for v in values)])
    write_csv(dest, rows)


def glb_json(src):
    with src.open("rb") as f:
        header = f.read(20)
        if len(header) != 20:
            raise ValueError("Short GLB header")
        magic, version, length, size, kind = struct.unpack("<4sIII4s", header)
        if (
            magic != b"glTF"
            or version != 2
            or length != src.stat().st_size
            or size > length - 20
            or size % 4
            or kind != b"JSON"
        ):
            raise ValueError("Expected a glTF 2.0 binary with an embedded JSON chunk")
        doc = json.loads(f.read(size))
    if doc.get("asset", {}).get("version") != "2.0":
        raise ValueError("Expected glTF 2.0")
    return doc


def transform(node):
    if "matrix" in node:
        if any(k in node for k in ("translation", "rotation", "scale")):
            raise ValueError("Both matrix and TRS supplied")
        m = np.asarray(node["matrix"], float).reshape(4, 4).T
    else:
        x, y, z, w = np.asarray(node.get("rotation", [0, 0, 0, 1]), float)
        norm = math.sqrt(x * x + y * y + z * z + w * w)
        if not math.isclose(norm, 1.0, abs_tol=1.0e-4):
            raise ValueError("Check joint quaternion")
        x, y, z, w = np.array([x, y, z, w]) / norm
        m = np.eye(4)
        m[:3, :3] = np.array(
            [
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
            ]
        ) @ np.diag(node.get("scale", [1, 1, 1]))
        m[:3, 3] = node.get("translation", [0, 0, 0])
    if not np.isfinite(m).all() or not np.allclose(m[3], [0, 0, 0, 1]):
        raise ValueError("Invalid node transform")
    return m


def skeleton(doc):
    nodes = doc["nodes"]

    def checked(i):
        if type(i) != int or not 0 <= i < len(nodes):
            raise ValueError("Invalid node reference")
        return i

    parents = {}
    for i, node in enumerate(nodes):
        for child in node.get("children", []):
            if checked(child) in parents:
                raise ValueError("Multiple parents")
            parents[child] = i
    joints = {checked(i) for skin in doc.get("skins", []) for i in skin["joints"]}
    if not joints:
        raise ValueError("No skin joints in this file")
    by_name = {}
    for i in joints:
        by_name.setdefault(nodes[i].get("name", "").lower(), []).append(i)
    result = {}
    for s in ("L", "R"):
        for key in JOINTS:
            code = key + "." + s
            labels = (code.lower(), ALIASES[key] + "_" + s.lower())
            matched = [j for label in labels for j in by_name.get(label, [])]
            if len(matched) != 1:
                raise ValueError("Need one unambiguous joint for " + code)
            seen = set()
            i = matched[0]
            m = np.eye(4)
            while True:
                if i in seen:
                    raise ValueError("Cyclic skeleton")
                seen.add(i)
                m = transform(nodes[i]) @ m
                if i not in parents:
                    break
                i = parents[i]
            result[code] = m[:3, 3]
    return result


def compare(name, src, out):
    if out.resolve() == src.resolve():
        raise ValueError("Use a different path for the report")
    target = spans(reference(name)[0])
    got = spans(skeleton(glb_json(src)))
    rows = [["角色", "骨段", "專案 (cm)", "GLB (cm)", "GLB 減專案 (mm)", "差異 (%)"]]
    for key, t in target.items():
        g = got[key]
        rows.append([name, key, f"{t:.3f}", f"{g:.3f}", f"{10*(g-t):.2f}", f"{100*(g/t-1):.2f}"])
    write_csv(out, rows)
    print(
        "Largest absolute difference (mm)",
        round(max(abs(got[k] - t) * 10 for k, t in target.items()), 3),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    actions = p.add_subparsers(dest="action", required=True)
    emit = actions.add_parser("sheet")
    emit.add_argument("dest", type=Path)
    read = actions.add_parser("compare")
    read.add_argument("name", choices=PEOPLE)
    read.add_argument("src", type=Path)
    read.add_argument("out", type=Path)
    args = p.parse_args()
    if args.action == "sheet":
        sheet(args.dest)
    else:
        compare(args.name, args.src, args.out)
