"""Original source frame ranges and timing relative to the 25 fps song."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from voice import BOUNDS

TAKES = {"11": (1, 32, 127), "19": (48, 85, 118), "28d": (81, 111, 162), "30b": (74, 111, 150)}
FPS = 25


def timing(cut):
    first, last, original = TAKES[cut]
    a, b = BOUNDS[cut]
    ratio = (b - a) / original
    offset = round((first - 1) * ratio)
    count = round(last * ratio) - offset
    return offset, count


def source_frames(cut):
    first, last, total = TAKES[cut]
    a, b = BOUNDS[cut]
    offset, count = timing(cut)
    return [min(last, max(first, 1 + round((offset + i) * total / (b - a)))) for i in range(count)]


def audio_filter(cut):
    offset, count = timing(cut)
    start = (BOUNDS[cut][0] + offset) / FPS
    d = count / FPS
    return f"atrim=start={start}:duration={d},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,afade=t=out:st={d-.035:.3f}:d=0.035"
