"""Shared timing in original song frames, with Blender's one-based frame numbers."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from voice import BOUNDS

FPS = 25
LEAD = 12
COUNT = 72
CUT = "11"
START = (BOUNDS[CUT][0] - LEAD) / FPS
DURATION = COUNT / FPS


def elapsed(frame):
    return (frame - 1 - LEAD) / FPS


AUDIO_FILTER = f"atrim=start={START}:duration={DURATION},asetpts=PTS-STARTPTS,afade=t=in:d=0.023,afade=t=out:st={DURATION-.063:.3f}:d=0.063"
