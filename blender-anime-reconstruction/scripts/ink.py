"""How far the ink of the drawing lies from the ink of the model, per part of the face and per view, in pixels of the drawing.

  python ink.py views.json parts.json shots_before shots_after … [--dark 75] [--sheets DIR] [--out score.json]

shots_*: folders written by `shoot.mjs page.html DIR --views views.json` (any zoom).
parts.json: boxes [left, top, right, bottom] in pixels of the drawing file, per view. `shift` = pixels to the left and right in which the best place may be searched,
for drawings whose axis is not exact (slanted, side). Every version gets the same search, so the comparison stays fair:
  {"head_front": {"brow": [100, 200, 400, 240], "eye": [100, 250, 400, 340]}, "head_slant": {"shift": 16, "brow": [700, 200, 900, 240]}}

Ink = darker than --dark (0..255). Black hair or cloth inside a box counts as ink too: draw the boxes around it, or photograph without hair.
The number says how well the lines lie, not whether the face is alive. --sheets writes pictures: drawing red, model blue, both black.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

FAR = 30      # pixels of the drawing: a line that is missing altogether counts this much


def moved(a, d):
    r = np.zeros_like(a)
    w = a.shape[1]
    r[:, max(0, d):w + min(0, d)] = a[:, max(0, -d):w - max(0, d)]
    return r


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("views"), a.add_argument("parts"), a.add_argument("shots", nargs="+")
    a.add_argument("--dark", type=int, default=75), a.add_argument("--sheets"), a.add_argument("--out")
    o = a.parse_args()
    if not 0 < o.dark <= 255:
        a.error("need --dark in 1..255")
    def digest(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    protocol = dict(views=digest(o.views), parts=digest(o.parts), dark=o.dark, far_px=FAR, images={}, sizes={})
    fixed = {s: {} for s in o.shots}
    views, parts = (json.loads(Path(f).read_text("utf-8")) for f in (o.views, o.parts))
    table, shifts = {s: {} for s in o.shots}, {s: {} for s in o.shots}
    for view, boxes in parts.items():
        if view not in views:
            a.error(f"{view} is not in {o.views}")
        v, boxes = views[view], dict(boxes)
        reach, (x, y, w, h) = int(boxes.pop("shift", 0)), v["crop"]
        if not boxes or not 0 <= reach < w:
            a.error(f"{view}: need boxes and 0 <= shift < width")
        protocol["images"][view] = digest(Path(o.views).parent / v["image"])
        for name, (l, t, r, b) in boxes.items():
            if not (x <= l < r <= x + w and y <= t < b <= y + h):
                a.error(f"{view} {name}: the box leaves the crop {v['crop']}")
        for shots in o.shots:
            p = Image.open(Path(shots) / f"{view}.png").convert("L")
            z = p.width / w
            if protocol["sizes"].setdefault(view, p.size) != p.size:
                a.error(f"{view}: use identical shot dimensions across candidates")
            if abs(p.height / h - z) > .02 or z < 1:
                a.error(f"{shots}/{view}.png is {p.size}, the crop is {w} x {h}")
            ref = Image.open(Path(o.views).parent / v["image"]).convert("L").crop((x, y, x + w, y + h)).resize(p.size, Image.LANCZOS)
            ref, model = np.array(ref) < o.dark, np.array(p) < o.dark
            to_ref, to_model, best = distance_transform_edt(~ref), distance_transform_edt(~model) if model.any() else np.full(model.shape, 1e9), None
            for d in range(-reach, reach + 1):
                k = round(d * z)
                m, away, row = moved(model, k), None, {}
                away = np.full(to_model.shape, 1e9)
                away[:, max(0, k):away.shape[1] + min(0, k)] = to_model[:, max(0, -k):away.shape[1] - max(0, k)]
                for name, (l, t, r, b) in boxes.items():
                    s = np.s_[round((t - y) * z):round((b - y) * z), round((l - x) * z):round((r - x) * z)]
                    if not ref[s].any():
                        a.error(f"{view} {name}: no ink of the drawing in this box, look at the box or at --dark")
                    one = np.minimum(away[s][ref[s]], FAR * z).mean()
                    two = np.minimum(to_ref[s][m[s]], FAR * z).mean() if m[s].any() else FAR * z
                    row[f"{view} {name}"] = round(float(one + two) / 2 / z, 2)
                if d == 0:
                    fixed[shots].update(row)
                if best is None or sum(row.values()) < sum(best[0].values()) - 1e-9 or (sum(row.values()) == sum(best[0].values()) and abs(d) < abs(best[1])):
                    best = row, d, m
            table[shots].update(best[0])
            shifts[shots][view] = best[1]
            if o.sheets:
                Path(o.sheets).mkdir(parents=True, exist_ok=True)
                c = np.full((*ref.shape, 3), 255, np.uint8)
                c[ref & ~best[2]], c[best[2] & ~ref], c[ref & best[2]] = (220, 40, 40), (50, 90, 220), (0, 0, 0)
                Image.fromarray(c).save(Path(o.sheets) / f"{Path(shots).name}_{view}.png")
    wide = max(len(k) for k in next(iter(table.values()))) + 2
    print("".ljust(wide), *[Path(s).name.rjust(12) for s in o.shots])
    for k in table[o.shots[0]]:
        print(k.ljust(wide), *[f"{table[s][k]:12.2f}" for s in o.shots])
    mean = {s: round(float(np.mean(list(t.values()))), 2) for s, t in table.items()}
    print("mean".ljust(wide), *[f"{mean[s]:12.2f}" for s in o.shots])
    print("shift used:", shifts)
    if o.out:
        fixed_mean = {s: round(float(np.mean(list(t.values()))), 2) for s,t in fixed.items()}
        Path(o.out).write_text(json.dumps(dict(dark=o.dark, parts=table, mean=mean, shift=shifts,
            fixed_parts=fixed, fixed_mean=fixed_mean, protocol=protocol), ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    main()
