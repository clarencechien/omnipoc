"""Conform the final table performance and verify the eyes from the evaluated rigs."""

import argparse
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

import cheers_table_edit as editor
from cheers_edit import PREFIX, BASE
from cheers_blocking import MARKS
from cheers_eyeline import ATTENTION
from cheers_lens import dialogue
from cheers_sight import shot
from cheers_hand_ids import check_receipt
from cut_motion import digest

SCRIPTS = (
    "cheers_exchange.py",
    "cheers_exchange_check.py",
    "cheers_flow.py",
    "cheers_tailoring.py",
    "cheers_lens.py",
    "cheers_sight.py",
)
NAMES = {"table": "exchange", "table-lyrics": "exchange-lyrics", "mv-table": "mv-exchange"}


def validate_eyes(eyes):
    """The comparison is over the same visible frames and targets for both takes."""
    if set(eyes) != set(MARKS):
        raise ValueError("Expected both eyes of the entire company")
    rows = {}
    for name, r in eyes.items():
        attention = r["attention"]
        cue = ATTENTION[name][0]
        focus = attention["focus"]
        before, after = r["prior_axes"], r["axes"]
        if (
            attention["cue"] != cue
            or attention["range"] != [cue - 6, cue + 1]
            or focus["count"] != len(focus["frames"])
            or sorted(set(focus["frames"])) != focus["frames"]
            or len(focus["frames"]) < 4
            or not all(
                cue - 26 <= i <= cue - 17 or cue + 23 <= i <= cue + 31 for i in focus["frames"]
            )
            or after["dental_tests"] != 146
            or after["dental_hits"]
            or r["surface"]["relaxed_lip_gap_mm"] >= 0.4
        ):
            raise ValueError("Check lip seal, smile and dates for " + name)
        for source, key, rim in (
            (before, "initial_deg", "initial_rim_deg"),
            (after, "final_deg", "rim_deg"),
        ):
            if (
                source["readback"] != 292
                or source["open_eyes"] != focus["count"] * 2
                or source["rim_eyes"] != 16
                or not 0 <= source["origin_max_mm"] <= 0.002
                or not 0 <= source["solve_max_deg"] <= 0.005
                or not 0 < source["world_step_max_deg"] < 18
                or not abs(source["partner_deg"] - focus[key]) <= 0.002
                or not abs(source["rim_deg"] - focus[rim]) <= 0.002
            ):
                raise ValueError("Missing or stale eye measurements for " + name)
        surfaces = {"Sclera.L", "Sclera.R", "Limbus.L", "Limbus.R"}
        hits = []
        for source in (before, after):
            contact = source["contact"]
            frames = contact["frames"]
            if contact["tests"] != 4 * 146 or set(frames) != surfaces:
                raise ValueError("Incomplete orbital mesh checks for " + name)
            totals = {"Sclera": 0, "Limbus": 0}
            for key, dates in frames.items():
                if sorted(set(dates)) != dates or any(
                    type(f) != int or not 1 <= f <= 146 for f in dates
                ):
                    raise ValueError("Invalid optical checks for " + name)
                totals[key.split(".")[0]] += len(dates)
            hits.append(totals)
        if any(hits[1].values()):
            raise ValueError("A surface crosses an outer eyelid of " + name)
        first, last = shot(name)
        shown = before["cut"]["frames"]
        if (
            shown != after["cut"]["frames"]
            or len(shown) < 4
            or shown != sorted(set(shown))
            or not first <= shown[0] <= shown[-1] <= last
            or not 0 <= after["cut"]["mean_deg"] < before["cut"]["mean_deg"]
            or not after["cut"]["peak_deg"] < 10
        ):
            raise ValueError("Unmatched open eyes in the two-shot of " + name)
        for source in (before, after):
            part = source["cut"]
            if (
                not part["rays"] == len(shown) * 2
                or not 0 <= part["mean_deg"] <= part["peak_deg"] <= 180
            ):
                raise ValueError("Bad two-shot measurement for " + name)
        for field in ("partner_deg", "rim_deg"):
            if not 0 <= after[field] < before[field] <= 180:
                raise ValueError("Expected closer alignment on " + field + " for " + name)
        rows[name] = dict(
            lid_contacts=hits,
            beat_samples=focus["count"],
            cut_frames=len(shown),
            cut_deg=[before["cut"]["mean_deg"], after["cut"]["mean_deg"]],
            eyes=[before["partner_deg"], after["partner_deg"]],
            rim=[before["rim_deg"], after["rim_deg"]],
        )

    def mean(field, idx):
        return round(math.fsum(row[field][idx] for row in rows.values()) / len(rows), 4)

    return dict(
        people=rows,
        two_shot_deg=[mean("cut_deg", i) for i in (0, 1)],
        partner_deg=[mean("eyes", i) for i in (0, 1)],
        rim_deg=[mean("rim", i) for i in (0, 1)],
    )


def evidence(report):
    if "sections" in report:
        from cheers_sections import check_sections

        check_sections(report)
    for k in SCRIPTS:
        if report["scripts"].get(k) != digest(M / k):
            raise ValueError("New take requires a fresh proof for " + k)
    if set(report.get("hands", {})) != set(MARKS):
        raise ValueError("Missing the independent wrist buffers")
    for row in report["hands"].values():
        check_receipt(row, digest(M / "cheers_hand_ids.py"))
    return validate_eyes(report["eyes"])


def edit(folder, proof, out, base=BASE):
    out.mkdir(parents=True, exist_ok=True)
    gaze = evidence(json.loads(proof.read_bytes()))
    with TemporaryDirectory(dir=out) as td, dialogue():
        raw = Path(td)
        editor.edit(folder, proof, raw, base)
        for key, name in NAMES.items():
            src = raw / (PREFIX + key + ".mp4")
            target = out / (PREFIX + name + ".mp4")
            meta = json.loads(src.with_suffix(".json").read_bytes())
            if digest(src) != meta["sha256"] or meta["clearance_sha256"] != digest(proof):
                raise ValueError("Mismatched source and receipts")
            meta.update(gaze=gaze)
            src.replace(target)
            target.with_suffix(".json").write_text(
                json.dumps(meta, indent=2, allow_nan=False) + "\n"
            )
        (raw / (PREFIX + "table.jpg")).replace(out / (PREFIX + "exchange.jpg"))
    print("Verified partner and rim angles", gaze["partner_deg"], gaze["rim_deg"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("folder", "proof", "out"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--base", type=Path, default=BASE)
    opt = parser.parse_args()
    edit(opt.folder.resolve(), opt.proof.resolve(), opt.out.resolve(), opt.base.resolve())
