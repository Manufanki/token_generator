import json
import os

import bpy
from bpy_extras.io_utils import ExportHelper

from . import ptpg
from .geometry import build_token, rebuild, grid_location, ensure_mm_units
from .utils import tokens, prune_list, existing_sides, update_distances, delete_hierarchy


def _add_to_list(context, root):
    tp = context.scene.tui_property
    item = tp.tokenlist.add()
    item.name = root.name
    item.obj = root
    tp.tokenlist_data_index = len(tp.tokenlist) - 1


class TOKEN_OT_generate(bpy.types.Operator):
    """Generate a set of distinct leg patterns with Poisson disk sampling (PTPG) and build a token for each.
Existing tokens are kept and respected"""
    bl_idname = "token.generate"
    bl_label = "Generate token set"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        prune_list(context)
        tp = context.scene.tui_property
        o = tp.options()
        new = ptpg.generate(o, existing=existing_sides(context))
        if tp.count > 0:
            new = new[:tp.count]
        if not new:
            self.report({'WARNING'}, "No pattern fits these constraints. Increase the base diameter, lower the pattern distance or turn off 'Avoid right triangles'.")
            return {'CANCELLED'}
        start = len(tokens(context))
        for i, sides in enumerate(new):
            root = build_token(context, tp.next_token_id, sides, tp, grid_location(start + i, tp))
            tp.next_token_id += 1
            _add_to_list(context, root)
        update_distances(context)
        self.report({'INFO'}, f"Created {len(new)} tokens")
        return {'FINISHED'}


class TOKEN_OT_add(bpy.types.Operator):
    """Add one token whose pattern is as far as possible from all existing ones"""
    bl_idname = "token.add"
    bl_label = "Add token"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        prune_list(context)
        tp = context.scene.tui_property
        o = tp.options()
        sides, d = ptpg.best_single(o, existing=existing_sides(context))
        if sides is None:
            self.report({'WARNING'}, "No pattern fits these constraints")
            return {'CANCELLED'}
        if d < o["distance"]:
            self.report({'WARNING'}, f"Best new pattern is only {d:.1f} mm from an existing one (pattern distance {o['distance']:.1f} mm). The set is full for these constraints.")
        root = build_token(context, tp.next_token_id, sides, tp, grid_location(len(tokens(context)), tp))
        tp.next_token_id += 1
        _add_to_list(context, root)
        update_distances(context)
        return {'FINISHED'}


class TOKEN_OT_rebuild(bpy.types.Operator):
    """Rebuild the 3D models of all tokens with the current model settings (patterns stay the same)"""
    bl_idname = "token.rebuild"
    bl_label = "Rebuild models"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        prune_list(context)
        tp = context.scene.tui_property
        for root in tokens(context):
            rebuild(context, root, tp)
        return {'FINISHED'}


class TOKEN_OT_update(bpy.types.Operator):
    """Recalculate the distance of every token to its nearest pattern and check the constraints"""
    bl_idname = "token.update"
    bl_label = "Check tokens"

    def execute(self, context):
        prune_list(context)
        update_distances(context)
        tp = context.scene.tui_property
        o = tp.options()
        problems = []
        for root in tokens(context):
            p = root.token_property
            bad = ptpg.check(list(p.sides), o)
            if p.distance and p.distance < o["distance"]:
                bad.append(f"only {p.distance:.1f} mm from another pattern")
            if bad:
                problems.append(f"#{p.token_id}: {', '.join(bad)}")
        if problems:
            self.report({'WARNING'}, "; ".join(problems))
        else:
            self.report({'INFO'}, "All tokens satisfy the constraints")
        return {'FINISHED'}


class TOKEN_OT_remove(bpy.types.Operator):
    """Delete the selected token"""
    bl_idname = "token.remove"
    bl_label = "Remove token"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        tp = context.scene.tui_property
        idx = tp.tokenlist_data_index
        if not (0 <= idx < len(tp.tokenlist)):
            return {'CANCELLED'}
        root = tp.tokenlist[idx].obj
        if root is not None and root.name in bpy.data.objects:
            coll = root.token_property.token_coll
            delete_hierarchy(root)
            if coll is not None and len(coll.all_objects) == 0:
                bpy.data.collections.remove(coll)
        tp.tokenlist.remove(idx)
        tp.tokenlist_data_index = min(idx, len(tp.tokenlist) - 1)
        update_distances(context)
        return {'FINISHED'}


class TOKEN_OT_move(bpy.types.Operator):
    """Move the selected token up or down in the list"""
    bl_idname = "token.move"
    bl_label = "Move token"
    direction: bpy.props.EnumProperty(items=[('UP', "Up", ""), ('DOWN', "Down", "")])

    def execute(self, context):
        tp = context.scene.tui_property
        idx = tp.tokenlist_data_index
        new = idx - 1 if self.direction == 'UP' else idx + 1
        if 0 <= idx < len(tp.tokenlist) and 0 <= new < len(tp.tokenlist):
            tp.tokenlist.move(idx, new)
            tp.tokenlist_data_index = new
        return {'FINISHED'}


class TOKEN_OT_export_foundry(bpy.types.Operator, ExportHelper):
    """Export all patterns as JSON for the Foundry module tui-vtt (Patterns tab > Import)"""
    bl_idname = "token.export_foundry"
    bl_label = "Export for Foundry"
    filename_ext = ".json"
    filter_glob: bpy.props.StringProperty(default="*.json", options={'HIDDEN'})

    def execute(self, context):
        prune_list(context)
        tp = context.scene.tui_property
        tol = tp.tolerance if tp.tolerance > 0 else None
        patterns = [ptpg.foundry_pattern(r.token_property.token_id, list(r.token_property.sides), r.token_property.token_name, tol, tp.distance) for r in tokens(context)]
        data = {"module": "tui-vtt", "version": 1, "legDiameter": tp.leg_diameter, "baseDiameter": tp.base_diameter, "patterns": patterns}
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        self.report({'INFO'}, f"Exported {len(patterns)} patterns")
        return {'FINISHED'}


def _export_stl(ob, path):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    if hasattr(bpy.ops.wm, "stl_export"):
        bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, global_scale=1.0, apply_modifiers=True)
    else:
        bpy.ops.export_mesh.stl(filepath=path, use_selection=True, global_scale=1.0)


class TOKEN_OT_export_stl(bpy.types.Operator):
    """Export one STL per token part (base, conductor) into a folder, in millimetres"""
    bl_idname = "token.export_stl"
    bl_label = "Export STL files"
    directory: bpy.props.StringProperty(subtype='DIR_PATH')

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        prune_list(context)
        n = 0
        # STL is unit-less: export 1 unit = 1 mm regardless of the scene unit scale
        scale = context.scene.unit_settings.scale_length
        context.scene.unit_settings.scale_length = 1.0
        try:
            for root in tokens(context):
                for child in root.children:
                    if child.type == 'MESH':
                        _export_stl(child, os.path.join(self.directory, f"{child.name}.stl"))
                        n += 1
        finally:
            context.scene.unit_settings.scale_length = scale
        self.report({'INFO'}, f"Exported {n} STL files")
        return {'FINISHED'}


blender_classes = [TOKEN_OT_generate, TOKEN_OT_add, TOKEN_OT_rebuild, TOKEN_OT_update, TOKEN_OT_remove, TOKEN_OT_move,
                   TOKEN_OT_export_foundry, TOKEN_OT_export_stl]


def register():
    for c in blender_classes:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(blender_classes):
        bpy.utils.unregister_class(c)
