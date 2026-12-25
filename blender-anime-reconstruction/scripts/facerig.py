"""Blender helpers for a face with shape keys. Nothing here is exported to GLB except the shape keys themselves: call it after the GLB is written, before the .blend is saved.

  import runpy
  rig = runpy.run_path(".../facerig.py")
  rig["controls"]("表情控制", place=(.3, 0, 1.5))      one object whose custom properties (0..1) drive the shape keys of the same name on every mesh
  rig["in_front"](brow, .04)                             brows drawn over the fringe: moved towards the active camera along the line of sight
  rig["ink"](head, .0016)                                outline: a slightly larger shell that is seen from its inside only
"""
import bpy


def controls(name="表情控制", place=(.3, 0, 1.5), notes=None):
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys]
    keys = list(dict.fromkeys(b.name for o in meshes for b in o.data.shape_keys.key_blocks[1:]))
    if not keys:
        raise ValueError("no mesh has shape keys")
    c = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(c)
    c.empty_display_type, c.empty_display_size, c.location, c.rotation_euler, c.hide_render = "CIRCLE", .05, place, (1.5708, 0, 0), True
    for k in keys:
        c[k] = 0.0
        c.id_properties_ui(k).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, default=0.0, description=(notes or {}).get(k, k))
    for o in meshes:
        for b in o.data.shape_keys.key_blocks[1:]:
            d = b.driver_add("value").driver
            d.type = "AVERAGE"      # needs no Python expression, so the file works without allowing scripts
            v = d.variables.new()
            v.name, v.type = "v", "SINGLE_PROP"
            v.targets[0].id = c
            v.targets[0].data_path = '["%s"]' % bpy.utils.escape_identifier(b.name)
    return c


def one_sided(material):
    """the back of the faces becomes transparent, whatever the shader is"""
    t = material.node_tree
    out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    if not out.inputs["Surface"].links:
        return
    source = out.inputs["Surface"].links[0].from_socket
    side, clear, mix = t.nodes.new("ShaderNodeNewGeometry"), t.nodes.new("ShaderNodeBsdfTransparent"), t.nodes.new("ShaderNodeMixShader")
    x, y = out.location
    side.location, clear.location, mix.location, out.location = (x, y + 260), (x, y - 160), (x + 220, y), (x + 440, y)
    t.links.new(side.outputs["Backfacing"], mix.inputs[0])
    t.links.new(source, mix.inputs[1])
    t.links.new(clear.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], out.inputs["Surface"])


def in_front(obj, metres=.04, name="眉毛透過頭髮"):
    g = bpy.data.node_groups.new(name, "GeometryNodeTree")
    g.is_modifier = True
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    s = g.interface.new_socket("距離", in_out="INPUT", socket_type="NodeSocketFloat")
    s.default_value, s.subtype = metres, "DISTANCE"
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    def node(kind, x, y, operation=None):
        n = g.nodes.new(kind)
        n.location = x, y
        if operation:
            n.operation = operation
        return n
    start, end, camera = node("NodeGroupInput", -800, 200), node("NodeGroupOutput", 500, 100), node("GeometryNodeInputActiveCamera", -800, -100)
    where, here = node("GeometryNodeObjectInfo", -600, -100), node("GeometryNodeInputPosition", -600, -350)
    sight, unit = node("ShaderNodeVectorMath", -400, -150, "SUBTRACT"), node("ShaderNodeVectorMath", -200, -150, "NORMALIZE")
    step, move = node("ShaderNodeVectorMath", 0, -100, "SCALE"), node("GeometryNodeSetPosition", 250, 100)
    where.transform_space = "RELATIVE"
    for a, b in ((camera.outputs[0], where.inputs["Object"]), (where.outputs["Location"], sight.inputs[0]), (here.outputs[0], sight.inputs[1]), (sight.outputs[0], unit.inputs[0]), (unit.outputs[0], step.inputs[0]),
                 (start.outputs[1], step.inputs["Scale"]), (start.outputs[0], move.inputs["Geometry"]), (step.outputs[0], move.inputs["Offset"]), (move.outputs[0], end.inputs[0])):
        g.links.new(a, b)
    m = obj.modifiers.new(name, "NODES")
    m.node_group = g
    for material in {m for m in obj.data.materials if m and m.use_nodes}:      # otherwise the far brow shines through the head
        one_sided(material)
    return m


def ink(obj, metres=.0016, color=(.02, .012, .01), name="描線"):
    mat = bpy.data.materials.new("ink_outline")
    mat.use_nodes, mat.use_backface_culling, mat.diffuse_color = True, True, (*color, 1)
    t = mat.node_tree
    t.nodes.clear()
    out, e = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*color, 1)
    t.links.new(e.outputs[0], out.inputs["Surface"])
    one_sided(mat)
    slot = len(obj.data.materials)
    if not slot:
        raise ValueError(f"{obj.name} needs its own material before it gets an outline")
    obj.data.materials.append(mat)
    m = obj.modifiers.new(name, "SOLIDIFY")
    m.thickness, m.offset, m.use_flip_normals, m.use_rim, m.material_offset = metres, 1, True, False, slot
    return m
