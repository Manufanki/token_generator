import bpy

from . import ptpg


def _sel_token(self, context):
    from .utils import select_token
    select_token(self, context)


class ObjectPointerProperties(bpy.types.PropertyGroup):
    obj: bpy.props.PointerProperty(type=bpy.types.Object)


class TokenProperties(bpy.types.PropertyGroup):
    """Stored on the token's root object"""
    is_token: bpy.props.BoolProperty(default=False)
    token_id: bpy.props.IntProperty(name="ID", default=-1, min=-1)
    token_name: bpy.props.StringProperty(name="Name", default="")
    sides: bpy.props.FloatVectorProperty(name="Sides (mm)", size=3, precision=1)
    distance: bpy.props.FloatProperty(name="Nearest pattern (mm)", default=0.0, precision=1)
    token_coll: bpy.props.PointerProperty(type=bpy.types.Collection)


D = ptpg.DEFAULTS


class TuiProperties(bpy.types.PropertyGroup):
    next_token_id: bpy.props.IntProperty(name="Next ID", default=1, min=0)
    tokenlist_data_index: bpy.props.IntProperty(update=_sel_token)
    tokenlist: bpy.props.CollectionProperty(type=ObjectPointerProperties)

    # --- pattern constraints (PTPG) -----------------------------------------
    base_diameter: bpy.props.FloatProperty(name="Base diameter", default=D["base_diameter"], min=10, max=200, unit='NONE', description="Carrier disc diameter in mm. 25 mm bases leave room for very few patterns; 40-60 mm work well")
    leg_diameter: bpy.props.FloatProperty(name="Leg diameter", default=D["leg_diameter"], min=2, max=20, description="Conductive leg diameter in mm (IR frames: 6-8 mm so the legs block the beams)")
    min_side: bpy.props.FloatProperty(name="Min side", default=D["min_side"], min=5, max=100, description="Legs closer than this merge into one touch on most controllers (mm)")
    max_side: bpy.props.FloatProperty(name="Max side", default=D["max_side"], min=5, max=200, description="Upper limit for a triangle side (mm); the base diameter also limits it")
    distance: bpy.props.FloatProperty(name="Pattern distance r", default=D["distance"], min=1, max=50, description="Minimum difference between two patterns (mm). Use about 3x the touch error of your screen")
    min_side_std: bpy.props.FloatProperty(name="Min shape spread σ", default=D["min_side_std"], min=0, max=30, description="Excludes near-equilateral triangles whose rotation is ambiguous (mm)")
    min_angle: bpy.props.FloatProperty(name="Min angle", default=D["min_angle"], min=0, max=59, description="Excludes flat triangles whose legs nearly line up (degrees)")
    optimize: bpy.props.BoolProperty(name="Avoid right triangles", default=D["optimize"], description="PTPG constraint (e): stops a leg from vanishing on capacitive grids. Costs patterns; can be off for IR frames")
    pitch: bpy.props.FloatProperty(name="Electrode pitch", default=D["pitch"], min=0, max=20, description="Electrode pitch of the capacitive panel (mm), used by constraint (e)")
    count: bpy.props.IntProperty(name="How many", default=0, min=0, description="Number of tokens to create; 0 = as many as fit")

    # --- printable model -----------------------------------------------------
    base_height: bpy.props.FloatProperty(name="Base height", default=3.0, min=0.5, max=20)
    leg_height: bpy.props.FloatProperty(name="Leg height", default=3.0, min=0.5, max=20, description="Legs stick out this far below the base")
    conductor: bpy.props.BoolProperty(name="Conductive star + top pad", default=True, description="Connects all legs through the base to a pad on top (print in conductive filament / line with copper tape). Needed for passive tokens on capacitive screens")
    pad_diameter: bpy.props.FloatProperty(name="Top pad diameter", default=16.0, min=0, max=100)
    spoke_width: bpy.props.FloatProperty(name="Spoke width", default=4.0, min=1, max=20)
    engrave: bpy.props.BoolProperty(name="Engrave ID and front arrow", default=True)
    tolerance: bpy.props.FloatProperty(name="Export tolerance", default=0.0, min=0, max=15, description="Tolerance written to the Foundry export (mm); 0 = 0.4 x pattern distance")

    def options(self):
        return dict(ptpg.DEFAULTS, base_diameter=self.base_diameter, leg_diameter=self.leg_diameter, min_side=self.min_side,
                    max_side=self.max_side, distance=self.distance, min_side_std=self.min_side_std, min_angle=self.min_angle,
                    optimize=self.optimize, pitch=self.pitch)


blender_classes = [ObjectPointerProperties, TokenProperties, TuiProperties]


def register():
    for c in blender_classes:
        bpy.utils.register_class(c)
    bpy.types.Scene.tui_property = bpy.props.PointerProperty(type=TuiProperties)
    bpy.types.Object.token_property = bpy.props.PointerProperty(type=TokenProperties)


def unregister():
    del bpy.types.Scene.tui_property
    del bpy.types.Object.token_property
    for c in reversed(blender_classes):
        bpy.utils.unregister_class(c)
