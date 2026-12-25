"""Which parts of a GLB are bit for bit the same as before, changed, new or gone. For repairs that must not touch the rest of the character.

  python same.py before.glb after.glb [--may "^(Head|Brow|Lash|Eye|Iris|Mouth)"]

Compares positions, normals, texture coordinates, shape keys, triangles, place of the part, material and pictures. Only standard Python is needed.
With --may (regular expression for part names) it ends with exit code 1 as soon as any other part changed, came or went.
"""
import argparse
import hashlib
import json
import re
import struct
import sys

SIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
WIDE = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT2=4, MAT3=9, MAT4=16)


def load(path):
    b = open(path, "rb").read()
    if b[:4] != b"glTF":
        sys.exit(f"{path} is not a GLB")
    n = struct.unpack("<I", b[12:16])[0]
    g, data = json.loads(b[20:20 + n]), b[28 + n:]
    views, digest = g.get("bufferViews", []), lambda x: hashlib.sha256(x).hexdigest()

    def raw(i):
        q = g["accessors"][i]
        v, one = views[q["bufferView"]], SIZE[q["componentType"]] * WIDE[q["type"]]
        start, step = v.get("byteOffset", 0) + q.get("byteOffset", 0), v.get("byteStride", one)
        return b"".join(data[start + k * step:start + k * step + one] for k in range(q["count"])) if step != one else data[start:start + one * q["count"]]

    def values(i):
        q = g["accessors"][i]
        return json.dumps([q["type"], q["componentType"], q["count"], q.get("sparse")]).encode() + (raw(i) if "bufferView" in q else b"")

    pictures = [digest(data[views[i["bufferView"]].get("byteOffset", 0):][:views[i["bufferView"]]["byteLength"]]) if "bufferView" in i else i.get("uri", "") for i in g.get("images", [])]

    def material(i):
        def plain(x):      # the numbers of textures change with the order of export, their pictures do not
            if isinstance(x, dict):
                return {k: pictures[g["textures"][v]["source"]] if k == "index" else plain(v) for k, v in x.items()}
            return [plain(v) for v in x] if isinstance(x, list) else x
        return json.dumps(plain(g["materials"][i]), sort_keys=True).encode()

    parts = {}
    for node in g["nodes"]:
        if "mesh" not in node:
            continue
        mesh, h, triangles = g["meshes"][node["mesh"]], hashlib.sha256(), 0
        h.update(json.dumps([node.get(k) for k in ("translation", "rotation", "scale", "matrix", "extras")] + [(mesh.get("extras") or {}).get("targetNames")], sort_keys=True).encode())
        for p in mesh["primitives"]:
            h.update(material(p["material"]) if "material" in p else b"")
            for i in [p["indices"]] * ("indices" in p) + [p["attributes"][k] for k in sorted(p["attributes"])] + [t[k] for t in p.get("targets", []) for k in sorted(t)]:
                h.update(values(i))
            triangles += g["accessors"][p["indices"] if "indices" in p else p["attributes"]["POSITION"]]["count"] // 3
        parts[node.get("name", "?")] = h.hexdigest(), triangles
    return parts, len(b)


a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument("before"), a.add_argument("after"), a.add_argument("--may")
o = a.parse_args()
(old, old_size), (new, new_size) = load(o.before), load(o.after)
total = lambda parts, names: sum(parts[k][1] for k in names)
same = [k for k in old if k in new and old[k][0] == new[k][0]]
groups = dict(changed=[k for k in old if k in new and old[k][0] != new[k][0]], gone=[k for k in old if k not in new], new=[k for k in new if k not in old])
print(f"same: {len(same)} parts, {total(old, same):,} triangles")
for name, some in groups.items():
    print(f"{name}: {len(some)}", *some)
print(f"triangles {total(old, old):,} -> {total(new, new):,}, file {old_size / 1e6:.2f} -> {new_size / 1e6:.2f} MB")
if o.may:
    outside = [k for some in groups.values() for k in some if not re.search(o.may, k)]
    print("outside the allowed parts:", *(outside or ["none"]))
    sys.exit(1 if outside else 0)
