"""Blender: measure in millimetres what every expression really moves, in the .blend and in the .glb that are handed over.

  blender -b --factory-startup --python-exit-code 1 --python faces.py -- faces.json report.json model.blend model.glb …

faces.json (metres, x = the character's left, y = up, z = front; all marks are looked up in the calm face):
  {"control": "表情控制",                             optional: object of the .blend whose custom properties drive the shape keys
   "marks":    {"corner": {"object": "Mouth", "material": "ink_lip", "box": [[0, 1], null, null], "end": ["x", "max", 0.0008]},
                "upper":  {"object": "Lash_L", "box": [[0.03, 0.034], [1.50, 1.53], null]}, …},
   "measures": {"corner": {"y": "corner"}, "eye": {"gap": ["upper", "lower"]}, "mouth": {"tall": "lip_middle"}, "look": {"x": "iris"}, …},
   "rules":    {"微笑": {"corner": 2.5}, "閉眼": {"eye": -10}, "張嘴": {"mouth": [8, 20]}, …}}
mark:     points of one object, narrowed by material, box (null = no limit) and end (axis, max or min, how far from the outermost point still counts)
measure:  x, y, z = mean place of a mark; wide, tall, deep = its extent; gap = lowest point of the first minus highest point of the second
rule:     change against the calm face at full strength, in mm. 2.5 = at least +2.5, -10 = at least 10 less, [8, 20] = between
Every shape key needs a rule. Half strength must lie exactly in the middle, and back at zero nothing may have moved. Ends with exit code 1 when anything fails.
"""
import json
import re
import sys

import bpy
import numpy as np

plan, report, *files = sys.argv[sys.argv.index("--") + 1:]
plan = json.load(open(plan, encoding="utf-8"))
AXIS = dict(x=0, y=1, z=2)
bare = lambda name: re.sub(r"\.\d{3}$", "", name)
bad, result = [], {}


def keyed():
    return [o for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys]


def points():
    """every mesh with shape keys, as it stands now, in the shared coordinates"""
    bpy.context.view_layer.update()
    graph, r = bpy.context.evaluated_depsgraph_get(), {}
    for o in keyed():
        e = o.evaluated_get(graph)
        v = np.empty(len(e.data.vertices) * 3, np.float32)
        e.data.vertices.foreach_get("co", v)
        m = np.array(e.matrix_world)
        w = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        r[bare(o.name)] = np.c_[w[:, 0], w[:, 2], -w[:, 1]]
    return r


def find(mark, calm):
    name = mark["object"]
    o = next((o for o in keyed() if bare(o.name) == name), None)
    if o is None:
        return None
    ok = np.ones(len(calm[name]), bool)
    if "material" in mark:
        slots = {i for i, m in enumerate(o.data.materials) if m and re.search(mark["material"], bare(m.name))}
        ok[:] = False
        ok[[v for p in o.data.polygons if p.material_index in slots for v in p.vertices]] = True
    for axis, limit in enumerate(mark.get("box") or []):
        if limit:
            ok &= (calm[name][:, axis] >= limit[0]) & (calm[name][:, axis] <= limit[1])
    if "end" in mark and ok.any():
        axis, side, near = mark["end"]
        c = calm[name][:, AXIS[axis]] * (1 if side == "max" else -1)
        ok &= c >= c[ok].max() - near
    return name, np.flatnonzero(ok)


def read(now, marks):
    r = {}
    for name, how in plan["measures"].items():
        (kind, what), = how.items()
        p = [now[marks[m][0]][marks[m][1]] for m in ([what] if isinstance(what, str) else what)]
        if kind == "gap":
            v = p[0][:, 1].min() - p[1][:, 1].max()
        elif kind in AXIS:
            v = p[0][:, AXIS[kind]].mean()
        else:
            v = np.ptp(p[0][:, dict(wide=0, tall=1, deep=2)[kind]])
        r[name] = float(v) * 1000
    return r


def fits(value, rule):
    return rule[0] <= value <= rule[1] if isinstance(rule, list) else value >= rule if rule > 0 else value <= rule


def run(file, put, names):
    fail = lambda text: bad.append(f"{file}: {text}")
    for o in bpy.data.objects:      # a mirror or an outline would change the numbering of the points
        for m in o.modifiers:
            m.show_viewport = False
    for k in sorted(set(names) - set(plan["rules"])):
        fail(f"{k} has no rule")
    for k in names:
        put(k, 0.0)
    calm = points()
    marks = {k: find(m, calm) for k, m in plan["marks"].items()}
    lost = [k for k, m in marks.items() if m is None or not len(m[1])]
    if lost:
        fail("no points for the marks " + ", ".join(lost))
        return {}
    base, table = read(calm, marks), {}
    for k, rules in plan["rules"].items():
        if k not in names:
            fail(f"{k} is missing")
            continue
        put(k, 1.0)
        full = points()
        put(k, 0.5)
        half = points()
        put(k, 0.0)
        back = points()
        now = read(full, marks)
        change = {n: round(now[n] - base[n], 2) for n in now}
        missed = {n: [change[n], r] for n, r in rules.items() if not fits(change[n], r)}
        middle = max(float(np.abs((full[n] + calm[n]) / 2 - half[n]).max()) for n in calm) * 1000
        rest = max(float(np.abs(back[n] - calm[n]).max()) for n in calm) * 1000
        table[k] = dict(passed=not missed and middle < .01 and rest < .001, change_mm=change, missed=missed, half_error_mm=round(middle, 4), rest_error_mm=round(rest, 4))
        if missed:
            fail(f"{k} [change, rule] " + ", ".join(f"{n} {v}" for n, v in missed.items()))
        if middle >= .01 or rest >= .001:
            fail(f"{k} half strength off by {middle:.3f} mm, rest by {rest:.4f} mm")
    return dict(calm_mm={k: round(v, 2) for k, v in base.items()}, points={k: len(m[1]) for k, m in marks.items()}, table=table)


for file in files:
    if file.lower().endswith(".blend"):
        bpy.ops.wm.open_mainfile(filepath=file)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=file)
    names = sorted({b.name for o in keyed() for b in o.data.shape_keys.key_blocks[1:]})
    control = bpy.data.objects.get(plan.get("control", "")) if file.lower().endswith(".blend") else None
    if plan.get("control") and file.lower().endswith(".blend") and control is None:
        bad.append(f"{file}: no object {plan['control']}")

    def put(key, value):
        if control:
            control[key] = value
            control.update_tag()
        else:
            for o in keyed():
                b = o.data.shape_keys.key_blocks.get(key)
                if b:
                    b.value = value

    result[file] = r = run(file, put, names)
    t = r.get("table", {})
    print(f"== {file}: {sum(v['passed'] for v in t.values())} of {len(plan['rules'])} expressions pass")
    for k, v in t.items():
        print("  ", "ok " if v["passed"] else "NO ", k, {n: c for n, c in v["change_mm"].items() if abs(c) >= .3})
json.dump(dict(files=result, problems=bad), open(report, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("problems:", *(bad or ["none"]), sep="\n  ")
sys.exit(1 if bad else 0)
