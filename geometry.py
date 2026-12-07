"""
Printable token model. 1 Blender unit = 1 mm (the scene is switched to mm).

Z layout (screen is at z = -leg_height, seen from below):
  legs:      -leg_height .. 0
  base:       0 .. base_height
  conductor: legs + spokes (0 .. 1.2 mm inside the base) + centre column + top pad
The base has the conductor cut out, so base and conductor can be printed as two
materials (e.g. PLA + conductive filament) or the channels lined with copper tape.
"""
import math

import bpy
import bmesh

from . import ptpg


def ensure_mm_units(scene):
    us = scene.unit_settings
    if us.system != 'METRIC' or abs(us.scale_length - 0.001) > 1e-9:
        us.system = 'METRIC'
        us.scale_length = 0.001
        us.length_unit = 'MILLIMETERS'


def _collection(scene, name):
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        scene.collection.children.link(coll)
    return coll


def _mesh_object(name, bm, coll, parent=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def _cylinder(bm, x, y, z0, z1, r, segments=48):
    geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=r, radius2=r, depth=z1 - z0)
    bmesh.ops.translate(bm, verts=geom["verts"], vec=(x, y, (z0 + z1) / 2))


def _box_between(bm, p, q, width, z0, z1):
    """Bar from p to q (xy) of given width and z range"""
    dx, dy = q[0] - p[0], q[1] - p[1]
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return
    geom = bmesh.ops.create_cube(bm, size=1.0)
    verts = geom["verts"]
    bmesh.ops.scale(bm, vec=(length, width, z1 - z0), verts=verts)
    bmesh.ops.rotate(bm, verts=verts, cent=(0, 0, 0), matrix=__import__("mathutils").Matrix.Rotation(math.atan2(dy, dx), 3, 'Z'))
    bmesh.ops.translate(bm, verts=verts, vec=((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (z0 + z1) / 2))


def _boolean(target, cutter, op='DIFFERENCE'):
    mod = target.modifiers.new("tui_bool", 'BOOLEAN')
    mod.operation = op
    mod.object = cutter
    mod.solver = 'EXACT'
    if hasattr(mod, "use_self"):
        mod.use_self = True
    with bpy.context.temp_override(object=target, active_object=target):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def _text_mesh(body, size, coll):
    curve = bpy.data.curves.new("tui_text", 'FONT')
    curve.body = body
    curve.size = size
    curve.align_x = 'CENTER'
    curve.align_y = 'CENTER'
    curve.extrude = 1.0
    ob = bpy.data.objects.new("tui_text", curve)
    coll.objects.link(ob)
    deps = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(deps))
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.curves.remove(curve)
    tob = bpy.data.objects.new("tui_text_mesh", me)
    coll.objects.link(tob)
    return tob


def build_token(context, token_id, sides, s, location=(0.0, 0.0), name=""):
    """Create a token (root empty + base + conductor/legs) and return the root object"""
    scene = context.scene
    ensure_mm_units(scene)
    coll = _collection(scene, f"Token_{token_id}")

    root = bpy.data.objects.new(f"Token_{token_id}", None)
    root.empty_display_type = 'CIRCLE'
    root.empty_display_size = s.base_diameter / 2
    root.location = (location[0], location[1], 0)
    coll.objects.link(root)
    tp = root.token_property
    tp.is_token = True
    tp.token_id = token_id
    tp.token_name = name
    tp.sides = sides
    tp.token_coll = coll
    _build_children(context, root, s)
    return root


def _build_children(context, root, s):
    coll = root.token_property.token_coll
    sides = list(root.token_property.sides)
    # screen frame (y down) -> Blender (y up)
    legs = [(v[0], -v[1]) for v in ptpg.template_from_sides(sides)]
    R = s.base_diameter / 2
    H, T = s.leg_height, s.base_height

    # conductor: built from separate solids and boolean-unioned into one clean, manifold mesh
    parts = []
    for (x, y) in legs:
        bm = bmesh.new()
        _cylinder(bm, x, y, -H, 1.2, s.leg_diameter / 2, 32)
        parts.append(bm)
    if s.conductor:
        cx = sum(p[0] for p in legs) / 3
        cy = sum(p[1] for p in legs) / 3
        # slightly different z ranges avoid coplanar faces, which break exact booleans
        for k, p in enumerate(legs):
            bm = bmesh.new()
            _box_between(bm, p, (cx, cy), s.spoke_width, -0.3 - 0.02 * k, 1.0 + 0.02 * k)
            parts.append(bm)
        if s.pad_diameter > 0:
            bm = bmesh.new()
            _cylinder(bm, cx, cy, 0.2, T - 0.5, max(s.spoke_width, 4.0) / 2, 32)
            parts.append(bm)
            bm = bmesh.new()
            # pad stands 0.2 mm proud of the top so a finger or a metal mini touches it
            _cylinder(bm, cx, cy, T - 1.0, T + 0.2, s.pad_diameter / 2, 48)
            parts.append(bm)
    conductor = _mesh_object(f"Token_{root.token_property.token_id}_conductor", parts[0], coll, root)
    conductor.matrix_parent_inverse.identity()
    for bm in parts[1:]:
        piece = _mesh_object("tui_piece", bm, coll, root)
        piece.matrix_parent_inverse.identity()
        bpy.context.view_layer.update()
        _boolean(conductor, piece, 'UNION')
        me = piece.data
        bpy.data.objects.remove(piece, do_unlink=True)
        bpy.data.meshes.remove(me)

    # base disc
    bm = bmesh.new()
    _cylinder(bm, 0, 0, 0.0, T, R, 96)
    base = _mesh_object(f"Token_{root.token_property.token_id}_base", bm, coll, root)

    # place both at the root so the booleans work in world space
    for ob in (conductor, base):
        ob.matrix_parent_inverse.identity()
    context.view_layer.update()
    _boolean(base, conductor, 'DIFFERENCE')

    if s.engrave:
        # front arrow towards leg 0 (rotation 0 in Foundry), ID on the opposite side
        v0 = legs[0]
        ang = math.atan2(v0[1], v0[0])
        rim = R - 4.0
        tip = (math.cos(ang) * rim, math.sin(ang) * rim)
        back = (math.cos(ang) * (rim - 5), math.sin(ang) * (rim - 5))
        nx, ny = -math.sin(ang) * 2.5, math.cos(ang) * 2.5
        bm = bmesh.new()
        vs = [bm.verts.new((tip[0], tip[1], T - 0.6)), bm.verts.new((back[0] + nx, back[1] + ny, T - 0.6)), bm.verts.new((back[0] - nx, back[1] - ny, T - 0.6))]
        f = bm.faces.new(vs)
        ext = bmesh.ops.extrude_face_region(bm, geom=[f])
        bmesh.ops.translate(bm, verts=[e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)], vec=(0, 0, 2.0))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        arrow = _mesh_object("tui_arrow", bm, coll, root)
        txt = _text_mesh(str(root.token_property.token_id), 5.0, coll)
        txt.parent = root
        tx, ty = -math.cos(ang) * (R - 6), -math.sin(ang) * (R - 6)
        txt.location = (tx, ty, T - 0.6)
        context.view_layer.update()
        for cutter in (arrow, txt):
            try:
                _boolean(base, cutter, 'DIFFERENCE')
            finally:
                me = cutter.data
                bpy.data.objects.remove(cutter, do_unlink=True)
                bpy.data.meshes.remove(me)

    if not s.conductor:
        # without the conductor object the legs still must be printed: keep them as "legs"
        conductor.name = f"Token_{root.token_property.token_id}_legs"


def rebuild(context, root, s):
    for child in list(root.children):
        me = child.data
        bpy.data.objects.remove(child, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    _build_children(context, root, s)


def grid_location(index, s):
    step = s.base_diameter + 10
    cols = 5
    return ((index % cols) * step, -(index // cols) * step)
