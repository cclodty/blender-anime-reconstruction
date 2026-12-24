"""Blender: open each delivered file in an empty scene and write down what is really inside.

  blender -b --factory-startup --python-exit-code 1 --python survey.py -- report.json model.blend model.glb …

Lists objects, triangles, size, open edges, edges with more than two faces, faces without area, loose points, parts without texture coordinates,
shape keys with their largest movement, keys that are not at zero, textures that are not packed, and materials.
Open edges are not errors by themselves (hems, hidden borders). Compare them with what was planned.
"""
import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np

report, *files = sys.argv[sys.argv.index("--") + 1:]


def survey():
    r = dict(objects=0, triangles=0, size_m=None, low_m=None, others=sorted(o.type for o in bpy.data.objects if o.type != "MESH"), open_edges={}, over_used_edges={},
             zero_faces={}, loose_points={}, no_uv=[], keys={}, keys_not_zero=[], bones=sum(len(o.data.bones) for o in bpy.data.objects if o.type == "ARMATURE"),
             unpacked=[i.name for i in bpy.data.images if i.type == "IMAGE" and not i.packed_file], materials=sorted(m.name for m in bpy.data.materials if m.users))
    low, high = np.full(3, np.inf), np.full(3, -np.inf)
    for o in sorted((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: o.name):
        me = o.data
        me.calc_loop_triangles()
        r["objects"] += 1
        r["triangles"] += len(me.loop_triangles)
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        m = np.array(o.matrix_world)
        w = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        if not np.isfinite(w).all():
            raise ValueError(f"{o.name}: coordinates that are not numbers")
        if len(w):
            low, high = np.minimum(low, w.min(0)), np.maximum(high, w.max(0))
        b = bmesh.new()
        b.from_mesh(me)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-6)
        for k, n in (("open_edges", sum(len(e.link_faces) == 1 for e in b.edges)), ("over_used_edges", sum(len(e.link_faces) > 2 for e in b.edges)),
                     ("zero_faces", sum(f.calc_area() < 1e-12 for f in b.faces)), ("loose_points", sum(not p.link_faces for p in b.verts))):
            if n:
                r[k][o.name] = n
        b.free()
        if not me.uv_layers:
            r["no_uv"].append(o.name)
        if me.shape_keys:
            base, a = me.shape_keys.key_blocks[0], np.empty(len(me.vertices) * 3, np.float32)
            base.data.foreach_get("co", a)
            for s in me.shape_keys.key_blocks[1:]:
                c = np.empty_like(a)
                s.data.foreach_get("co", c)
                r["keys"].setdefault(s.name, {})[o.name] = round(float(np.linalg.norm((a - c).reshape(-1, 3), axis=1).max() * 1000), 2)      # mm
                if abs(s.value) > 1e-6:
                    r["keys_not_zero"].append(f"{o.name}: {s.name}")
    if r["objects"]:
        r["size_m"], r["low_m"] = [round(float(q), 4) for q in high - low], [round(float(q), 4) for q in low]
    return r


found = {}
for f in files:
    p = Path(f).resolve()
    if p.suffix.lower() == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(p))
    elif p.suffix.lower() in (".glb", ".gltf"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(p))
    else:
        raise SystemExit(f"cannot open {p.name}")
    r = found[p.name] = survey()
    r["file_mb"] = round(p.stat().st_size / 1e6, 2)
    print(f"SURVEY {p.name}: {r['objects']} objects, {r['triangles']} triangles, size (Blender x, y, z) {r['size_m']} m, lowest {r['low_m']}, shape keys {list(r['keys'])}, bones {r['bones']}, no texture coordinates {r['no_uv']}, open edges in {len(r['open_edges'])} objects")
Path(report).write_text(json.dumps(found, ensure_ascii=False, indent=1), "utf-8")
