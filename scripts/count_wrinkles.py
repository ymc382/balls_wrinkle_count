"""Count wrinkles in local images and emit JSON or CSV."""

import argparse
import csv
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import cv2

from walnut_wrinkles.pipeline import Settings, analyze, overlay, read_image


def main() -> int:
    """Run single-image or directory analysis."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    region = parser.add_mutually_exclusive_group()
    region.add_argument(
        "--mask", type=Path, help="Nonzero pixels define the analysis region"
    )
    region.add_argument(
        "--roi", type=int, nargs=4, metavar=("X", "Y", "WIDTH", "HEIGHT")
    )
    parser.add_argument(
        "--settings", type=Path, help="JSON object overriding default settings"
    )
    parser.add_argument("--format", choices=("json", "csv"), default="json")
    parser.add_argument(
        "--adaptive", action="store_true", help="Adapt to image scale and response"
    )
    parser.add_argument(
        "--overlay-dir", type=Path, help="Explicitly save numbered overlay images"
    )
    args = parser.parse_args()
    try:
        options = (
            json.loads(args.settings.read_text(encoding="utf-8-sig"))
            if args.settings
            else {}
        )
        if args.adaptive:
            options = {**options, "adaptive": True}
        settings = Settings(**options)
        mask = read_image(args.mask, mask=True) if args.mask else None
        files = (
            sorted(
                p
                for p in args.input.iterdir()
                if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg"}
            )
            if args.input.is_dir()
            else [args.input]
        )
        if not files:
            raise ValueError("No JPEG or PNG images found")
    except (OSError, TypeError, ValueError, cv2.error) as error:
        parser.error(str(error))

    rows = []
    for path in files:
        row = {
            "file": path.name,
            "status": "error",
            "count": None,
            "components": None,
            "ambiguous": None,
            "error": None,
            "settings": asdict(settings),
        }
        if not settings.adaptive:
            row["settings"].pop("adaptive")
        try:
            image = read_image(path)
            image_mask = mask
            if args.roi:
                x, y, width, height = args.roi
                h, w = image.shape[:2]
                if (
                    min(x, y) < 0
                    or min(width, height) < 1
                    or x + width > w
                    or y + height > h
                ):
                    raise ValueError(
                        "ROI must lie within the image and have positive size"
                    )
                image_mask = image[:, :, 0].copy() if image.ndim == 3 else image.copy()
                image_mask.fill(0)
                image_mask[y : y + height, x : x + width] = 1
            result = analyze(image, settings, image_mask)
            if args.overlay_dir:
                args.overlay_dir.mkdir(parents=True, exist_ok=True)
                ok, encoded = cv2.imencode(".png", overlay(image, result.trace))
                if not ok:
                    raise ValueError("Could not encode overlay")
                (args.overlay_dir / f"{path.name}.overlay.png").write_bytes(
                    encoded.tobytes()
                )
            row.update(
                status="ok",
                count=result.count,
                components=result.components,
                ambiguous=result.trace.ambiguous,
            )
        except (OSError, ValueError, cv2.error) as error:
            row["error"] = str(error)
        rows.append(row)

    if args.format == "json":
        print(json.dumps(rows, indent=2))
    else:
        writer = csv.DictWriter(
            sys.stdout, fieldnames=list(rows[0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(
            dict(row, settings=json.dumps(row["settings"])) for row in rows
        )
    return int(any(row["status"] != "ok" for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
