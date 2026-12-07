"""Read-only sampling of unscaled RGB(A) screenshots. Coordinates are half-open."""
import argparse
import json
from collections import Counter
from statistics import median

from PIL import Image


def html(rgb):
    return "#" + bytes(rgb).hex().upper()


def runs(values, minimum):
    start = 0
    for i in range(1, len(values) + 1):
        if i == len(values) or values[i] != values[start]:
            if i - start >= minimum:
                yield [start, i, html(values[start]), i - start]
            start = i


def sample(path, box, minimum):
    left, top, right, bottom = box
    with Image.open(path) as image:
        if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height):
            raise ValueError(f"{path}: box {box} outside {image.size} or empty")
        area = image.crop(box).convert("RGBA")
        if area.getchannel("A").getextrema()[0] != 255:
            raise ValueError(f"{path}: region has transparency, compare composited screenshots")
        colors = area.convert("RGB")
        pixels = colors.load()
        width, height = colors.size
        hist = Counter()
        profile = []
        for y in range(height):
            row = [pixels[x, y] for x in range(width)]
            hist.update(row)
            profile.append([top + y, html(tuple(round(median(c)) for c in zip(*row)))])
        result = dict(file=path, size=image.size, box=box,
                      top_colors=[[html(rgb), n] for rgb, n in hist.most_common(5)],
                      row_median=profile)
        if width == 1 or height == 1:
            vertical = width == 1
            offset = top if vertical else left
            line = ([pixels[0, y] for y in range(height)] if vertical
                    else [pixels[x, 0] for x in range(width)])
            result["axis"] = "y" if vertical else "x"
            result["runs"] = [[a + offset, b + offset, c, n]
                              for a, b, c, n in runs(line, minimum)]
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="+")
    parser.add_argument("--box", nargs=4, type=int, required=True,
                        metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"))
    parser.add_argument("--min-run", type=int, default=1, help="minimum identical pixels")
    args = parser.parse_args()
    if args.min_run < 1:
        parser.error("--min-run must be positive")
    try:
        print(json.dumps([sample(p, args.box, args.min_run) for p in args.images],
                         ensure_ascii=False, indent=2))
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
