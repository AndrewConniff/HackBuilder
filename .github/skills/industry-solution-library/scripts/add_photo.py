"""Add one approved photo to the library. It then replaces the artwork for that picture key.

    python add_photo.py industry-government photo.jpg --source "Brand Central, asset 12345" \
        --licence "Microsoft internal and event use" --approved-by "Your name"

Needs Pillow. Cuts the photo to both sizes and removes hidden data such as location.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLOCKED = re.compile(r"(365|office|powerpoint|word)\W*(stock|premium|creative)|stock images?\b.*(365|office)|premium creative"
                     r"|customer stor|/customers/|getty|shutterstock|istock|google|bing image", re.IGNORECASE)


def add(key: str, photo: Path, source: str, licence: str, approver: str, root: Path = ROOT) -> dict:
    from PIL import Image, ImageOps

    index_path = root / "assets" / "images.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    if key not in index["images"]:
        raise ValueError(f"Unknown picture key: {key}. See references/pictures.md.")
    if not all(value.strip() for value in (source, licence, approver)):
        raise ValueError("Source, licence and approver are all needed.")
    if BLOCKED.search(source):
        raise ValueError("This source is not allowed in a web app. See references/pictures.md.")
    files = {}
    with Image.open(photo) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")
    for size, (width, height) in index["sizes"].items():
        if image.width < width or image.height < height:
            raise ValueError(f"The photo is too small. It needs at least {width} x {height} pixels.")
        files[size] = f"assets/photos/{key}-{size}.webp"
        ImageOps.fit(image, (width, height), Image.Resampling.LANCZOS).save(root / files[size], "WEBP", quality=82)
    index["images"][key]["photo"] = {**files, "source": source, "licence": licence, "approvedBy": approver,
                                     "addedOn": date.today().isoformat()}
    index_path.write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return index["images"][key]["photo"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("key")
    parser.add_argument("photo", type=Path)
    parser.add_argument("--source", required=True)
    parser.add_argument("--licence", required=True)
    parser.add_argument("--approved-by", required=True)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(add(args.key, args.photo, args.source, args.licence, args.approved_by), indent=1))
    except ImportError:
        print("Not added: install Pillow first.", file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(f"Not added: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
