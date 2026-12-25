"""Render an ordered, normalized iris plan to an opaque PNG. See references/iris.md."""

import argparse
import json
import math
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required) | set(optional):
        raise ValueError(f"expected fields {required} with optional {optional}, got {obj!r}")


def vector(values, n):
    if not isinstance(values, list) or len(values) != n or not all(
        type(v) in (int, float) and 0 <= v <= 1 for v in values
    ):
        raise ValueError(f"expected {n} coordinates in [0,1], got {values!r}")
    return values


def swatch(spec, ref):
    if isinstance(spec, str) and re.fullmatch("#[0-9a-fA-F]{6}", spec):
        return tuple(bytes.fromhex(spec[1:]))
    fields(spec, ["sample"], ["radius"])
    if ref is None:
        raise ValueError("sample requires --reference")
    u, v = vector(spec["sample"], 2)
    r = spec.get("radius", 0)
    if type(r) is not int or r < 0 or r > max(ref.size):
        raise ValueError("radius must be an integer in reference pixels within the image size")
    w, h = ref.size
    x, y = min(int(u * w), w - 1), min(int(v * h), h - 1)
    patch = ref.crop((max(x-r, 0), max(y-r, 0), min(x+r+1, w), min(y+r+1, h)))
    if patch.getextrema()[3][0] < 255:
        raise ValueError(f"sample {spec} touches transparency")
    return tuple(ImageStat.Stat(patch).median[:3])


def mask(shape, size):
    w, h = size
    image = Image.new("1", size)
    draw = ImageDraw.Draw(image)
    if isinstance(shape, dict) and "ellipse" in shape:
        fields(shape, ["ellipse"])
        x, y, rx, ry = vector(shape["ellipse"], 4)
        if not rx or not ry:
            raise ValueError("ellipse radii must be positive")
        draw.ellipse(((x-rx)*w, (y-ry)*h, (x+rx)*w, (y+ry)*h), fill=1)
    else:
        fields(shape, ["polygon"])
        points = shape["polygon"]
        if not isinstance(points, list) or len(points) < 3:
            raise ValueError("expected at least three polygon points")
        xy = [vector(p, 2) for p in points]
        x, y = xy[0]
        if not any((a-x)*(d-y) != (b-y)*(c-x) for (a,b),(c,d) in zip(xy, xy[1:])):
            raise ValueError("polygon has no area")
        draw.polygon([(x*w, y*h) for x, y in xy], fill=1)
    return image


def render(plan, reference=None):
    fields(plan, ["size", "palette", "background", "layers"], ["ss", "shapes"])
    size, ss = plan["size"], plan.get("ss", 4)
    if not (isinstance(size, list) and len(size) == 2 and
            all(type(v) is int and v > 0 for v in [*size, ss]) and
            max(size)*ss <= 16384 and math.prod(size)*ss**2 <= 32_000_000):
        raise ValueError("invalid size or ss (max 16384 per working side and 32 MP total)")
    work = tuple(v * ss for v in size)
    shapes = plan.get("shapes", {})
    if not isinstance(shapes, dict) or not isinstance(plan["palette"], dict):
        raise ValueError("palette and shapes must be objects")
    if not isinstance(plan["layers"], list) or not plan["layers"]:
        raise ValueError("expected a nonempty layers array")
    ref = reference.convert("RGBA") if reference is not None else None
    colors = {k: swatch(v, ref) for k, v in plan["palette"].items()}
    canvas = Image.new("RGB", work, colors[plan["background"]])

    def region(value):
        return mask(shapes[value] if isinstance(value, str) else value, work)

    for i, layer in enumerate(plan["layers"]):
        try:
            fields(layer, ["shape", "color"], ["clip"])
            area = region(layer["shape"])
            if "clip" in layer:
                area = ImageChops.logical_and(area, region(layer["clip"]))
            if area.getbbox() is None:
                raise ValueError("empty shape after clipping")
            canvas.paste(colors[layer["color"]], (0, 0, *work), area)
        except (ValueError, KeyError, TypeError) as e:
            raise ValueError(f"layers[{i}] {e}") from e
    return canvas.resize(tuple(size), Image.Resampling.LANCZOS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    try:
        if args.out.suffix.lower() != ".png":
            raise ValueError("output must end in .png")
        plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
        if args.reference:
            with Image.open(args.reference) as image:
                result = render(plan, image)
        else:
            result = render(plan)
        with args.out.open("xb") as file:
            result.save(file, format="PNG")
    except (ValueError, KeyError, TypeError, OSError, Image.DecompressionBombError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
