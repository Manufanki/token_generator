import bpy

from . import ptpg


def tokens(context):
    """Token root objects that still exist"""
    tp = context.scene.tui_property
    return [item.obj for item in tp.tokenlist if item.obj is not None and item.obj.name in bpy.data.objects]


def prune_list(context):
    tp = context.scene.tui_property
    for i in reversed(range(len(tp.tokenlist))):
        o = tp.tokenlist[i].obj
        if o is None or o.name not in bpy.data.objects:
            tp.tokenlist.remove(i)


def existing_sides(context):
    return [list(o.token_property.sides) for o in tokens(context)]


def update_distances(context):
    objs = tokens(context)
    for o in objs:
        others = [list(x.token_property.sides) for x in objs if x != o]
        d = min((ptpg.feature_distance(list(o.token_property.sides), s) for s in others), default=0.0)
        o.token_property.distance = d


def select_token(self, context):
    idx = self.tokenlist_data_index
    if 0 <= idx < len(self.tokenlist) and self.tokenlist[idx].obj is not None:
        obj = self.tokenlist[idx].obj
        if context.view_layer.objects.get(obj.name) is None:
            return
        for o in context.selected_objects:
            o.select_set(False)
        obj.select_set(True)
        context.view_layer.objects.active = obj


def delete_hierarchy(obj):
    objs = [obj] + list(obj.children_recursive)
    for o in objs:
        data = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if data is not None and data.users == 0:
            if isinstance(data, bpy.types.Mesh):
                bpy.data.meshes.remove(data)
            elif isinstance(data, bpy.types.Curve):
                bpy.data.curves.remove(data)
