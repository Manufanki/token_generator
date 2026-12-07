import bpy


class TUI_UL_Tokenlist(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname):
        ob = item.obj
        if ob is None:
            layout.label(text="(deleted)", icon='ERROR')
            return
        p = ob.token_property
        r = context.scene.tui_property.distance
        row = layout.row(align=True)
        row.label(text=f"#{p.token_id}", icon='MESH_CIRCLE')
        row.prop(p, "token_name", text="", emboss=False)
        row.label(text=" / ".join(f"{s:.1f}" for s in p.sides))
        sub = row.row()
        sub.alert = 0 < p.distance < r
        sub.label(text=f"↔ {p.distance:.1f}" if p.distance else "↔ -")


class TUI_PT_Tokens(bpy.types.Panel):
    bl_label = "TUI Tokens"
    bl_idname = "TUI_PT_tokens"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'TUI'

    def draw(self, context):
        layout = self.layout
        tp = context.scene.tui_property
        row = layout.row()
        row.template_list("TUI_UL_Tokenlist", "", tp, "tokenlist", tp, "tokenlist_data_index", rows=6)
        col = row.column(align=True)
        col.operator("token.add", text="", icon='ADD')
        col.operator("token.remove", text="", icon='REMOVE')
        col.separator()
        col.operator("token.move", text="", icon='TRIA_UP').direction = 'UP'
        col.operator("token.move", text="", icon='TRIA_DOWN').direction = 'DOWN'
        col.separator()
        col.operator("token.update", text="", icon='CHECKMARK')

        row = layout.row(align=True)
        row.scale_y = 1.3
        row.operator("token.generate", icon='SHADERFX')
        row.prop(tp, "count", text="")
        layout.label(text="Tip: ↔ = distance to the nearest other pattern (mm); red if below r.", icon='INFO')

        box = layout.box()
        box.label(text="Export", icon='EXPORT')
        row = box.row(align=True)
        row.operator("token.export_foundry", icon='FILE_SCRIPT')
        row.operator("token.export_stl", icon='FILE_3D')
        box.prop(tp, "tolerance")


class TUI_PT_Patterns(bpy.types.Panel):
    bl_label = "Pattern constraints (PTPG)"
    bl_idname = "TUI_PT_patterns"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'TUI'
    bl_parent_id = "TUI_PT_tokens"

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        tp = context.scene.tui_property
        col = layout.column(align=True)
        col.prop(tp, "base_diameter", text="Base Ø (mm)")
        col.prop(tp, "leg_diameter", text="Leg Ø (mm)")
        col = layout.column(align=True)
        col.prop(tp, "min_side")
        col.prop(tp, "max_side")
        col.prop(tp, "distance")
        col.prop(tp, "min_side_std")
        col.prop(tp, "min_angle")
        col = layout.column(align=True)
        col.prop(tp, "optimize")
        sub = col.column()
        sub.enabled = tp.optimize
        sub.prop(tp, "pitch")


class TUI_PT_Model(bpy.types.Panel):
    bl_label = "Printable model"
    bl_idname = "TUI_PT_model"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'TUI'
    bl_parent_id = "TUI_PT_tokens"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        tp = context.scene.tui_property
        col = layout.column(align=True)
        col.prop(tp, "base_height")
        col.prop(tp, "leg_height")
        col = layout.column(align=True)
        col.prop(tp, "conductor")
        sub = col.column(align=True)
        sub.enabled = tp.conductor
        sub.prop(tp, "spoke_width")
        sub.prop(tp, "pad_diameter")
        layout.prop(tp, "engrave")
        layout.operator("token.rebuild", icon='FILE_REFRESH')


blender_classes = [TUI_UL_Tokenlist, TUI_PT_Tokens, TUI_PT_Patterns, TUI_PT_Model]


def register():
    for c in blender_classes:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(blender_classes):
        bpy.utils.unregister_class(c)
