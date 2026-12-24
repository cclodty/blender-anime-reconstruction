"""One table of cameras for all drawings. Used to read coordinates, to photograph the model and to lay both side by side.

views.json: {"head_front": {"image": "ref/head.png", "yaw": 0, "scale": 1000, "u0": 300, "v0": 1900, "crop": [80, 100, 440, 560]}, ...}
  yaw    degrees the character has turned: 0 front, 90 its left side, 180 back, -90 its right side
  scale  pixels per metre of this drawing
  u0     column of the body axis (x = z = 0),  v0 = row of the floor. Edges count from 0, the middle of the first pixel is 0.5. v0 may lie outside the picture
  crop   left, top, width, height
World: metres, x = the character's left, y = up, z = front. column = u0 + scale * (x cos yaw - z sin yaw), row = v0 - scale * y.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def table(path):
    data = json.loads(Path(path).read_text("utf-8"))
    for name, v in data.items():
        missing = {"image", "yaw", "scale", "u0", "v0", "crop"} - set(v)
        if missing or len(v["crop"]) != 4 or v["scale"] <= 0:
            raise ValueError(f"{name}: needs image, yaw, scale > 0, u0, v0, crop [x, y, w, h], missing {sorted(missing)}")
    return data


def drawing(view, base, crop=None):
    x, y, w, h = crop or view["crop"]
    with Image.open(Path(base) / view["image"]) as im:
        if x < 0 or y < 0 or x + w > im.width or y + h > im.height:
            raise ValueError("crop lies outside the drawing")
        return im.convert("RGB").crop((x, y, x + w, y + h))


def grid(view, base, out, crop, zoom, every):
    """Enlarged drawing. Columns are numbered from the body axis, rows as in the picture. A number belongs to the left or upper edge of its pixel."""
    x, y, w, h = crop or view["crop"]
    im, m = drawing(view, base, crop).resize((w * zoom, h * zoom), Image.NEAREST), 46
    page = Image.new("RGB", (im.width + m, im.height + m), "white")
    page.paste(im, (m, m))
    d, font = ImageDraw.Draw(page, "RGBA"), ImageFont.load_default(13)
    first = int(np.ceil(x - view["u0"]))
    for c in range(first, int(x + w - view["u0"]) + 1):
        X, big = m + (c + view["u0"] - x) * zoom, c % every == 0
        d.line([(X, m), (X, page.height)], fill=(255, 0, 80, 230) if c == 0 else (0, 90, 255, 150 if big else 45))
        if big:
            d.text((X, m - 8), str(c), fill="black", font=font, anchor="ms")
    for r in range(y, y + h + 1):
        Y, big = m + (r - y) * zoom, r % every == 0
        d.line([(m, Y), (page.width, Y)], fill=(0, 90, 255, 150 if big else 45))
        if big:
            d.text((m - 6, Y), str(r), fill="black", font=font, anchor="rm")
    page.save(out)
    return page.size


def ink(a):
    """0..1 where the drawing is darker than its surroundings, so that dark cloth does not count as a line"""
    from scipy.ndimage import percentile_filter
    g = np.asarray(a, float).mean(-1)
    return np.clip((percentile_filter(g, 65, size=9) - g - 14) / 26, 0, 1)[..., None]


def pair(views, base, shots, out, names, overlay, also=()):
    Path(out).mkdir(parents=True, exist_ok=True)
    done = []
    for name, v in views.items():
        photo = Path(shots) / f"{name}.png"
        if (names and name not in names) or not photo.is_file():
            continue
        b = Image.open(photo).convert("RGB")
        small = drawing(v, base)
        if abs(b.width / b.height - small.width / small.height) > .02:
            raise ValueError(f"{name}: photo and crop have different proportions")
        a = small.resize(b.size, Image.LANCZOS)
        cells = [a, b]
        if overlay:
            k = np.asarray(Image.fromarray((ink(small)[..., 0] * 255).astype("uint8")).resize(b.size, Image.BILINEAR))[..., None] / 255
            pale = 255 - (255 - np.asarray(b, float)) * .6
            cells.append(Image.fromarray((pale * (1 - k) + np.array([230, 20, 40]) * k).astype("uint8")))
        for folder in also:
            cells.append(Image.open(Path(folder) / f"{name}.png").convert("RGB").resize(b.size, Image.LANCZOS))
        page = Image.new("RGB", (sum(c.width for c in cells) + 10 * (len(cells) - 1), b.height), "white")
        for i, c in enumerate(cells):
            page.paste(c, (i * (b.width + 10), 0))
        page.save(Path(out) / f"{name}.png")
        done.append(name)
    if not done:
        raise ValueError("no photo matches a view, expected files such as head_front.png")
    return done


def turn(points, scale):
    """Real turn of an oblique drawing. points: name, x (front view, + = the character's left), d (side view, + = front), column in the oblique drawing. All in pixels."""
    if len(points) < 3:
        raise ValueError("give at least three points at different depths, four or more show whether they agree")
    names = [p[0] for p in points]
    x, d, u = np.array([[float(q) for q in p[1:]] for p in points]).T
    best = None
    for deg in np.arange(-90, 90.01, .1):      # negative: the drawing shows the character's right side
        t = scale * (x * np.cos(np.radians(deg)) - d * np.sin(np.radians(deg)))
        r = u - t - (u - t).mean()
        e = float(np.sqrt((r ** 2).mean()))
        if best is None or e < best[0]:
            best = (e, deg, float((u - t).mean()), r)
    e, deg, u0, r = best
    at45 = scale * (x - (d if deg >= 0 else -d)) * np.sqrt(.5)
    return dict(yaw=round(float(deg), 1), u0=round(u0, 2), rms_px=round(e, 2), off_px={n: round(float(q), 1) for n, q in zip(names, r)},
                rms_px_at_45=round(float(np.std(u - at45)), 2))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    m = p.add_subparsers(dest="job", required=True)
    g = m.add_parser("grid", help="enlarged drawing with numbered pixels")
    g.add_argument("views"), g.add_argument("name"), g.add_argument("out")
    g.add_argument("--crop", nargs=4, type=int, metavar=("X", "Y", "W", "H"))
    g.add_argument("--zoom", type=int, default=8), g.add_argument("--every", type=int, default=5)
    q = m.add_parser("pair", help="drawing, photo and optionally the photo under the drawn lines")
    q.add_argument("views"), q.add_argument("shots"), q.add_argument("out"), q.add_argument("names", nargs="*")
    q.add_argument("--overlay", action="store_true")
    q.add_argument("--also", action="append", default=[], metavar="FOLDER", help="one more cell from another folder of photos, for example the clay ones")
    t = m.add_parser("turn", help="measure the real turn of an oblique drawing")
    t.add_argument("--point", nargs=4, action="append", required=True, metavar=("NAME", "X", "D", "COLUMN"))
    t.add_argument("--scale", type=float, default=1., help="pixels of the oblique drawing per pixel of front and side view")
    a = p.parse_args()
    try:
        if a.job == "turn":
            print(json.dumps(turn(a.point, a.scale), ensure_ascii=False))
            return
        views, base = table(a.views), Path(a.views).resolve().parent
        if a.job == "grid":
            print(a.out, *grid(views[a.name], base, a.out, a.crop, a.zoom, a.every))
        else:
            print(*pair(views, base, a.shots, a.out, a.names, a.overlay, a.also))
    except (ValueError, OSError, KeyError) as exc:
        p.error(str(exc) if not isinstance(exc, KeyError) else f"unknown view {exc}")


if __name__ == "__main__":
    main()
