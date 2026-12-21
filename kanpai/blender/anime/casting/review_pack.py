"""Bundle the three-view and portrait comparison as one offline document."""

import argparse
import base64
from io import BytesIO
import json
from pathlib import Path

from PIL import Image

D = Path(__file__).resolve().parent
CAST = ("Bob", "Pony", "Lead", "Junior", "Senior", "Host")


def assets(work):
    yield work / "cast.jpg"
    yield work / "expression.jpg"
    for name in CAST:
        yield work / "lineup" / (name + ".jpg")
    yield D / "ref" / "previous.webp"


def picture(path, original):
    if path.suffix == ".webp":
        raw = path.read_bytes()
        media = "webp"
    elif original:
        raw = path.read_bytes()
        media = "jpeg"
    else:
        out = BytesIO()
        with Image.open(path) as pic:
            pic.save(out, format="WEBP", quality=92, method=4)
        raw = out.getvalue()
        media = "webp"
    return "data:image/" + media + ";base64," + base64.b64encode(raw).decode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    parser.add_argument(
        "--work", type=Path, default=D, help="Directory containing the portrait and turnaround boards"
    )
    parser.add_argument("--original", action="store_true", help="Keep the JPEG bytes instead of WebP")
    args = parser.parse_args()
    template = D / "review.html"
    if args.dest.suffix != ".html" or template.resolve() == args.dest.resolve():
        parser.error("Choose an HTML output file distinct from review.html")
    raw = template.read_text(encoding="utf-8")
    placeholder = "const embedded = null;"
    assert raw.count(placeholder) == 1
    data = [picture(path, args.original) for path in assets(args.work)]
    args.dest.parent.mkdir(exist_ok=True, parents=True)
    args.dest.write_text(
        raw.replace(placeholder, "const embedded = " + json.dumps(data) + ";"), encoding="utf-8"
    )
    print(args.dest, args.dest.stat().st_size, len(data), "boards")


if __name__ == "__main__":
    main()
