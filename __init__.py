bl_info = {
    "name": "TUI Token Generator",
    "author": "Manuel Fankhaenel",
    "version": (2, 0, 0),
    "blender": (3, 6, 0),
    "location": "View3D > Sidebar > TUI",
    "description": "Generates unique 3-leg patterns (PTPG) and printable tokens for the Foundry VTT module tui-vtt",
    "category": "Object",
}

import importlib

if "bpy" in locals():
    # reload sub-modules when the add-on is re-enabled during development
    from . import ptpg, properties, utils, geometry, main_ops, ui
    for m in (ptpg, properties, utils, geometry, main_ops, ui):
        importlib.reload(m)

import bpy

from . import ptpg, properties, utils, geometry, main_ops, ui


def register():
    properties.register()
    main_ops.register()
    ui.register()


def unregister():
    ui.unregister()
    main_ops.unregister()
    properties.unregister()
