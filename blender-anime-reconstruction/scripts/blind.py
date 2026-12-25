"""Pictures for two reviewers who must not know which version is which. The key stays outside the folder they get.

  node shoot.mjs before.html before --views views.json          node shoot.mjs before.html before_faces --free "a=0,0,1.5,.6" --free "b=-35,1,1.5,.6" --expr moods
  node shoot.mjs after.html  after  --views views.json          node shoot.mjs after.html  after_faces  (the same cameras)
  python blind.py views.json before after review --faces before_faces after_faces

Writes review/r1 and review/r2, one folder per reviewer:
  compare_*.png   drawing | X | Y in the camera of each drawing. X and Y change places between the two reviewers
  faces_*.png     every expression of both versions, mixed and lettered. No names, so that the reviewer says first what the face shows
and review_key.json beside the folder. Open it only after both answers are written down.
"""
import argparse
import json
import random
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument("views"), a.add_argument("before"), a.add_argument("after"), a.add_argument("out")
a.add_argument("--faces", nargs=2, metavar=("BEFORE", "AFTER")), a.add_argument("--columns", type=int, default=6), a.add_argument("--seed", type=int)
o = a.parse_args()
views, out, font, seed = json.loads(Path(o.views).read_text("utf-8")), Path(o.out), ImageFont.load_default(size=36), o.seed if o.seed is not None else random.SystemRandom().randrange(10 ** 9)
if out.exists():
    a.error(f"{out} exists already, give a new folder")
letter = lambda i: (chr(64 + i // 26) if i >= 26 else "") + chr(65 + i % 26)


def label(sheet, x, text):
    ImageDraw.Draw(sheet).text((x, 3), text, fill="black", font=font)


faces, cameras = {}, []
for version, folder in zip(("before", "after"), o.faces or ()):
    for f in sorted(Path(folder).glob("*.png")):
        camera, key = re.fullmatch(r"([^_]+)_(.+)", f.stem).groups()
        if camera not in cameras:
            cameras.append(camera)
        if key != "calm":
            faces.setdefault((version, key), {})[camera] = Image.open(f).convert("RGB")
if faces and len({p.size for c in faces.values() for p in c.values()}) != 1:
    a.error("the expression pictures differ in size, that would give the version away")
if any(len(c) != len(cameras) for c in faces.values()):
    a.error("both versions need the same cameras for the expressions")
key = dict(seed=seed)
for n in (1, 2):
    folder = out / f"r{n}"
    folder.mkdir(parents=True)
    order = ["before", "after"] if (seed + n) % 2 else ["after", "before"]
    k = key[f"r{n}"] = dict(X=order[0], Y=order[1], faces={})
    for name, v in views.items():
        x, y, w, h = v["crop"]
        shots = [Image.open(Path(getattr(o, version)) / f"{name}.png").convert("RGB") for version in order]
        if shots[0].size != shots[1].size:
            a.error(f"{name}: the two pictures differ in size")
        ref = Image.open(Path(o.views).parent / v["image"]).convert("RGB").crop((x, y, x + w, y + h)).resize(shots[0].size, Image.LANCZOS)
        sheet = Image.new("RGB", (3 * ref.width + 20, ref.height + 48), "white")
        for i, (p, text) in enumerate(zip([ref, *shots], ("Drawing", "X", "Y"))):
            sheet.paste(p, (i * (ref.width + 10), 48))
            label(sheet, i * (ref.width + 10) + 12, text)
        sheet.save(folder / f"compare_{name}.png")
    mixed = sorted(faces)
    random.Random(seed * 10 + n).shuffle(mixed)
    for start in range(0, len(mixed), o.columns):
        some = mixed[start:start + o.columns]
        w, h = next(iter(faces[some[0]].values())).size
        sheet = Image.new("RGB", (len(some) * w, len(cameras) * h + 48), "white")
        for i, which in enumerate(some):
            k["faces"][letter(start + i)] = " ".join(which)
            label(sheet, i * w + w // 2 - 12, letter(start + i))
            for j, c in enumerate(cameras):
                sheet.paste(faces[which][c], (i * w, 48 + j * h))
        sheet.save(folder / f"faces_{start // o.columns + 1}.png")
where = out.parent / f"{out.name}_key.json"
where.write_text(json.dumps(key, ensure_ascii=False, indent=1), "utf-8")
print(f"{out}/r1 and r2: {len(views)} comparisons, {len(faces)} expressions. The key is in {where}, keep it away from the reviewers")
