"""Find an individual arm's movement in the final 25 fps chapters.

These are search points from the chest-relative joint trajectories, not
classification of poses or visibility. A cutaway may be in front of a peak.
"""

from pathlib import Path
import json

NAMES = {
    "Lead": "主角",
    "Junior": "後輩",
    "Senior": "前輩",
    "Bob": "短髮女生",
    "Pony": "馬尾女生",
    "Host": "店長",
}
SIDES = {".R": "右", ".L": "左"}


def nearest(sample, samples, frames):
    """Invert sweep_sections.source_time with a one-based origin."""
    if any(type(i) != int or i < 1 for i in (sample, samples, frames)) or sample > samples:
        raise ValueError("Joint sample outside source")
    # Prefer the earlier picture in an exact tie.
    return min(frames, 1 + ((sample - 1) * 2 * frames + samples - 1) // (2 * samples))


def arms(shot, record, length):
    actors = record["actors"]
    if not actors or not set(actors).issubset(NAMES) or record["frames"] != length:
        raise ValueError((shot, "Check actors and frame count"))
    result = []
    for name, label in NAMES.items():
        if name not in actors:
            continue
        if name == "Senior" and shot == "15":
            label = "醫師"
        a = actors[name]
        if set(a["arms"]) != set(SIDES):
            raise ValueError((name, "Include both arms"))
        line = dict(who=name, label=label, samples=a["ticks"])
        for key, side in SIDES.items():
            data = a["arms"][key]

            def number(angle, tick):
                if not 0.0 <= angle <= 180.0:
                    raise ValueError((name, "Invalid angle"))
                return [nearest(tick, a["ticks"], length), angle, tick]

            changes = data["peak_step_deg_at_tick"]
            line[key] = [
                number(data["lift_deg"], data["lift_tick"]),
                number(*changes["Forearm"]),
                number(*changes["Wrist"]),
            ]
        result.append(line)
    return result


def load():
    return json.loads(Path(__file__).with_name("kanpai-sweep-rig.json").read_bytes())


def table(rig, shots, length, bounds, stamp):
    rows = []
    for k in shots:
        for pose in arms(k, rig[k], length[k]):
            arms_now = []
            for side in SIDES:
                frame, angle, _ = pose[side][0]
                arms_now.append(f"{stamp(bounds[k][0]+frame-1)} · 第 {frame} 格 · {angle:.1f}°")
            rows.append(f"| {k} | {pose['label']} | {arms_now[0]} | {arms_now[1]} |")
    return [
        "<details>",
        f"<summary>逐人查看左右手抬起的時間，共 {len(rows)} 個出場記錄</summary>",
        "",
        "取每一側上臂相對胸廓向下方向夾角最大時，最接近的正片影格。左右以角色本身為準。第 11、19、30b 鏡的骨架取樣數和正片格數不同，依快門時間換算。表中格號從每鏡第一格起算。遇到插鏡或前景遮擋時，請往前後找可見的動作。",
        "",
        "| 鏡 | 角色 | 右臂 | 左臂 |",
        "| --- | --- | --- | --- |",
        *rows,
        "",
        "</details>",
        "",
    ]
