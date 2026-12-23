"""Compare two authored rhythms to local onsets in the published soundtrack.

Musical attacks only. This is not a detector of applause in audio.
The shot starts at frame 1 in Blender and frame 0 on the chapter clock.
"""

import argparse
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.signal import correlate, find_peaks
from cut_motion import BASE, BOUNDS, FPS, sound

RATE = 24000
HZ = 200
WINDOW = (140.0, 167.0)


def audio():
    return np.frombuffer(
        subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-i",
                str(BASE),
                "-map",
                "0:a:0",
                "-ac",
                "1",
                "-ar",
                str(RATE),
                "-f",
                "f32le",
                "pipe:1",
            ]
        ),
        "<f4",
    )


def envelope(sample):
    bands = []
    # Use longer windows for the bass and short ones for high percussion.
    for block, low, high in [
        (2048, 40, 176),
        (1024, 200, 1200),
        (1024, 1200, 4850),
        (512, 4900, 11850),
    ]:
        windows = np.lib.stride_tricks.sliding_window_view(np.pad(sample, block // 2), block)[
            :: RATE // HZ
        ]
        i, j = int(low * block / RATE), int(high * block / RATE) + 1
        spec = np.abs(np.fft.rfft(windows * np.hanning(block).astype("f"))[:, i:j])
        energy = 20 * np.log10(1 + 4.0 * spec)
        change = np.maximum(0, energy[3:] - maximum_filter1d(energy[:-3], 3, axis=1))
        flux = gaussian_filter1d(np.r_[np.zeros(3), change.mean(1)], 2)
        gain = np.percentile(flux, 95)
        if gain <= 1.0e-7:
            raise ValueError("Expected a musical excerpt")
        bands.append(flux / gain)
    return np.mean(bands, axis=0)


def attacks(curve, origin):
    centered = curve - curve.mean()
    corr = correlate(centered, centered, mode="full")[len(curve) - 1 :]
    low, high = int(HZ * 0.40), int(HZ * 0.80)
    if len(curve) < high or not np.isfinite(curve).all() or corr[0] <= 0:
        raise ValueError("Not enough signal to measure a pulse")
    corr /= corr[0]
    lag = int(np.argmax(corr[low : high + 1])) + low
    peaks = find_peaks(curve, distance=int(HZ * 0.18), height=np.percentile(curve, 64))[0]
    positions = 1 + (origin + peaks / HZ - BOUNDS["27"][0] / FPS) * FPS
    selection = (positions >= 97) & (positions <= 265)
    return positions[selection], lag / HZ, float(corr[lag])


def relative(impacts, onsets):
    if not len(impacts) or not len(onsets):
        raise ValueError("Need marks and sound onsets")
    delta = np.asarray(impacts)[:, None] - np.asarray(onsets)[None]
    which = np.abs(delta).argmin(1)
    error = delta[np.arange(len(delta)), which]
    return dict(
        nearest_attack_frames=np.round(onsets[which], 3).tolist(),
        signed_offset_frames=np.round(error, 3).tolist(),
        mean_absolute_frames=round(float(abs(error).mean()), 3),
        mean_absolute_ms=round(float(abs(error).mean()) * 1000 / FPS, 2),
        peak_absolute_ms=round(float(abs(error).max()) * 1000 / FPS, 2),
    )


def evaluate(work):
    timing = json.loads((work / "wrist-travel.json").read_text())["timing"]
    waveform = audio()
    start, end = (int(t * RATE) for t in WINDOW)
    peaks, period, correlation = attacks(envelope(waveform[start:end]), WINDOW[0])
    for variant, record in timing.items():
        record.update(relative(record["impacts"], peaks))
    return dict(
        shot="27",
        actor="Lead",
        audio=sound(BASE),
        window_seconds=WINDOW,
        fps=FPS,
        onset_grid_hz=HZ,
        onset_frames=np.round(peaks, 3).tolist(),
        dominant_period_seconds=period,
        peak_autocorrelation=round(correlation, 3),
        note="Distance to the nearest musical attack, not to a separate hand-clap recording. Revised timing was chosen using this excerpt.",
        takes=timing,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("report", type=Path)
    args = p.parse_args()
    report = evaluate(args.work)
    args.report.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    for key, data in report["takes"].items():
        print(key, data["mean_absolute_ms"], "ms", data["max_wrist_step_mm"], "mm")
