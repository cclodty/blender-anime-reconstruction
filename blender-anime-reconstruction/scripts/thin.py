"""Blender: export a GLB with fewer triangles but unchanged shading. The opened .blend is never saved.

  blender -b --factory-startup model.blend --python-exit-code 1 --python thin.py -- light.glb plan.json

plan.json   {"HairCap": 0.5, "Boot_*": 0.6, "*": 1, "_join": {"Boots": ["Boot_*", "Sole_*"], "Cuffs": ["Cuff*"]}}
  name or prefix* = share of the triangles that is kept (the longest match wins, default 1)
  _join = parts put together where they use the same material. Clothes that shall be changed separately stay in groups of their own
Objects with shape keys are neither thinned nor joined. Prints open edges before and after: thinning must not open a seam.
"""
import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix
from mathutils.kdtree import KDTree

out, plan = sys.argv[sys.argv.index("--") + 1:][:2]
PLAN = json.loads(Path(plan).read_text("utf-8"))
GROUPS = PLAN.pop("_join", {})


def match(name, pattern):
    return name.startswith(pattern[:-1]) if pattern.endswith("*") else name == pattern


def share(name):
    hits = [k for k in PLAN if match(name, k)]
    return float(PLAN[max(hits, key=len)]) if hits else 1.


def opened(me):
    """edges with one face, edges with more than two, counted after equal points are joined"""
    b = bmesh.new()
    b.from_mesh(me)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-6)
    n = [len(e.link_faces) for e in b.edges]
    b.free()
    return n.count(1), sum(k > 2 for k in n)


def triangles(me):
    me.calc_loop_triangles()
    return len(me.loop_triangles)


def thinned(me, keep):
    """Edge collapse. The shading normals are fetched from the full mesh, and only from corners that face the same way, so creases stay sharp."""
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    corner = np.empty(len(me.loops), int)
    me.loops.foreach_get("vertex_index", corner)
    n0 = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get("vector", n0)
    co, n0 = co.reshape(-1, 3), n0.reshape(-1, 3).astype(float)
    tree = KDTree(len(corner))
    for j, i in enumerate(corner):
        tree.insert(co[i], j)
    tree.balance()
    b = bmesh.new()
    b.from_mesh(me)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-6)      # otherwise the seams between equal points would open
    b.verts.index_update()
    inner = [v.index for v in b.verts if all(len(e.link_faces) != 1 for e in v.link_edges)]
    if not inner:      # a plain ribbon: every point lies on an open border. An empty group would lock nothing
        b.free()
        return None
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new("_thin", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.vertex_groups.new(name="_inner").add(inner, 1., "REPLACE")
    d = ob.modifiers.new("d", "DECIMATE")
    d.ratio, d.use_collapse_triangulate, d.vertex_group = keep, True, "_inner"      # open borders stay as they are, the next part may share them
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    new.polygons.foreach_set("use_smooth", np.ones(len(new.polygons), bool))
    normals = [None] * len(new.loops)
    for f in new.polygons:
        fn = np.array(f.normal)
        for li in f.loop_indices:
            near = tree.find_n(new.vertices[new.loops[li].vertex_index].co, 24)
            r0 = max(near[0][2], 1e-5)
            w = np.array([1 / (r + .3 * r0) ** 2 if r < 3 * r0 + 1e-4 else 0. for _, _, r in near])
            a = np.array([n0[j] for _, j, _ in near])
            s = (a * (w * np.clip(a @ fn - .45, 0, 1))[:, None]).sum(0)
            normals[li] = tuple(s / np.linalg.norm(s)) if np.linalg.norm(s) > 1e-9 else tuple(fn)
    new.normals_split_custom_set(normals)
    return new


meshes = sorted((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: o.name)
total, bad = [sum(triangles(o.data) for o in meshes)], []
for o in meshes:      # a copy mirrored by negative scale would be inside out once it is joined
    if o.matrix_world.determinant() < 0 and not o.data.shape_keys:
        if o.data.users > 1:
            o.data = o.data.copy()
        o.data.transform(o.matrix_world)
        o.data.flip_normals()
        o.matrix_world = Matrix()
for o in meshes:
    keep = share(o.name)
    if o.data.shape_keys or keep >= 1:
        continue
    if o.data.users > 1:
        o.data = o.data.copy()
    t0, e0, old, name = triangles(o.data), opened(o.data), o.data, o.data.name
    new = thinned(old, keep)
    if new is None:
        print(f"THIN {o.name}: left as it is, all its points lie on open borders")
        continue
    o.data = new
    bpy.data.meshes.remove(old)
    o.data.name = name
    e1 = opened(o.data)
    print(f"THIN {o.name}: {t0} -> {triangles(o.data)} triangles, open edges {e0[0]} -> {e1[0]}, shared by more than two faces {e0[1]} -> {e1[1]}")
    if e1[0] > e0[0]:
        bad.append(o.name)
if bad:
    raise SystemExit("more open edges than before, nothing written: " + ", ".join(bad))
for group, patterns in GROUPS.items():
    sets = {}
    for o in [o for o in bpy.data.objects if o.type == "MESH" and not o.data.shape_keys and any(match(o.name, p) for p in patterns)]:
        mats = [m.name for m in o.data.materials if m]
        sets.setdefault((mats[0] if mats else "", str(o.get("line", True))), []).append(o)
    for (mat, _), parts in sorted(sets.items()):
        if len(parts) > 1:
            for p in parts[1:]:      # joining matches texture coordinates by layer name, tress.py calls its layer FlowUV
                for layer, first in zip(p.data.uv_layers, parts[0].data.uv_layers):
                    layer.name = first.name
            with bpy.context.temp_override(active_object=parts[0], object=parts[0], selected_objects=parts, selected_editable_objects=parts):
                bpy.ops.object.join()
        parts[0].name = parts[0].data.name = f"{group}_{mat}" if len(sets) > 1 else group
bpy.ops.export_scene.gltf(filepath=str(Path(out).resolve()), export_format="GLB", export_apply=False, export_extras=True, export_cameras=False, export_lights=False)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
total.append(sum(triangles(o.data) for o in meshes))
print(f"THIN total: {total[0]} -> {total[1]} triangles, {len(meshes)} objects, {Path(out).stat().st_size / 1e6:.2f} MB")
