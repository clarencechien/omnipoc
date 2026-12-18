"""Blender entry point. Extend the pilot without modifying the original scenes."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "cast"), str(HERE.parent / "full")]
import generate, cast
from portrait import portrait
import design
import performance, wardrobe


def main():
    cast.portrait = portrait
    generate.Player.sample = performance.animate(generate.Player.sample)
    cast.limb = wardrobe.limb
    cast.hand_model = wardrobe.hands
    cast.scarf = wardrobe.scarf
    create = generate.create

    def create_scene(c, width):
        s = create(c, width)
        design.finish(s, generate.Player.instances)
        design.coverage(s)
        wardrobe.fit(s, generate.Player.instances)
        s.frame_set(1)
        return s

    generate.create = create_scene
    generate.main()


if __name__ == "__main__":
    main()
