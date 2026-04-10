# Copyright (c) 2019 Elie Michel
#
# This file is part of MapsModelsImporter

import bpy
from bpy_extras.io_utils import ImportHelper
from bpy.props import StringProperty, IntProperty, EnumProperty
from bpy.types import Operator

from .google_maps import importCapture, MapsModelsImportError
from .preferences import getPreferences


# ---- Popup dialogs ----

class MMI_OT_MessagePopup(Operator):
    """Show a popup message"""
    bl_idname = "mmi.message_popup"
    bl_label = "Maps Models Importer"

    message: StringProperty(default="")
    icon: StringProperty(default='INFO')

    def execute(self, context):
        return {'FINISHED'}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=400)

    def draw(self, context):
        layout = self.layout
        for line in self.message.split('\n'):
            layout.label(text=line)


class IMP_OP_GoogleMapsCapture(Operator, ImportHelper):
    """Import a capture of a Google Maps frame recorded with RenderDoc"""
    bl_idname = "import_rdc.google_maps"
    bl_label = "Import Google Maps Capture"

    filename_ext = ".rdc"

    filter_glob: StringProperty(
        default="*.rdc",
        options={'HIDDEN'},
        maxlen=1024,
    )

    max_blocks: IntProperty(
        name="Max Blocks",
        description="Maximum number of tiles to import (-1 = no limit)",
        default=-1,
    )

    lod_mode: EnumProperty(
        name="LOD Mode",
        description="Which LOD level to import. Missing areas are auto-filled from nearby LODs",
        items=[
            ('BEST', "Best Quality",
             "For each position, keep only the highest-detail tile. "
             "Deduplicates overlapping LODs. Recommended"),
            ('LOD0', "LOD0 - Finest Only",
             "Import only the smallest/finest tiles. "
             "Missing areas auto-filled from LOD1/LOD2"),
            ('LOD1', "LOD1 - Medium Only",
             "Import only medium-size tiles. "
             "Missing areas auto-filled from LOD0/LOD2"),
            ('LOD2', "LOD2 - Coarse Only",
             "Import only large/coarse tiles. "
             "Missing areas auto-filled from LOD1/LOD3"),
            ('ALL', "All LODs (No Dedup)",
             "Import everything without deduplication"),
        ],
        default='BEST',
    )

    min_tex_size: EnumProperty(
        name="Min Texture",
        description="Skip tiles with textures smaller than this",
        items=[
            ('0', "No Filter", "Import all textures"),
            ('256', "256px+", "Skip tiny textures"),
            ('512', "512px+", "Only high-res textures"),
        ],
        default='0',
    )

    def execute(self, context):
        pref = getPreferences(context)
        min_tex = int(self.min_tex_size)

        import time
        t_start = time.time()

        # Show wait cursor
        context.window.cursor_set('WAIT')

        try:
            importCapture(
                context, self.filepath, self.max_blocks, pref,
                lod_mode=self.lod_mode,
                min_tex_size=min_tex,
            )
            error = None
        except MapsModelsImportError as err:
            error = err.args[0]
        finally:
            context.window.cursor_set('DEFAULT')

        elapsed = time.time() - t_start

        if error is not None:
            self.report({'ERROR'}, error)
            # Show error popup
            bpy.ops.mmi.message_popup('INVOKE_DEFAULT',
                message=f"Import Failed\n\n{error[:200]}",
                icon='ERROR')
        else:
            msg = f"Import complete! ({elapsed:.1f}s)"
            self.report({'INFO'}, msg)
            # Show success popup
            bpy.ops.mmi.message_popup('INVOKE_DEFAULT',
                message=f"Import Complete\n\n"
                        f"Time: {elapsed:.1f}s\n"
                        f"File: {self.filepath.split(chr(92))[-1].split('/')[-1]}",
                icon='INFO')

        return {'FINISHED'}

    def draw(self, context):
        layout = self.layout
        layout.label(text="Import Settings", icon='SETTINGS')

        box = layout.box()
        box.label(text="LOD & Quality", icon='MOD_DECIM')
        box.prop(self, "lod_mode")
        box.prop(self, "min_tex_size")

        box2 = layout.box()
        box2.label(text="Advanced", icon='PREFERENCES')
        box2.prop(self, "max_blocks")


def menu_func_import(self, context):
    self.layout.operator(IMP_OP_GoogleMapsCapture.bl_idname, text="Google Maps Capture (.rdc)")


def register():
    bpy.utils.register_class(MMI_OT_MessagePopup)
    bpy.utils.register_class(IMP_OP_GoogleMapsCapture)
    bpy.types.TOPBAR_MT_file_import.append(menu_func_import)


def unregister():
    bpy.types.TOPBAR_MT_file_import.remove(menu_func_import)
    bpy.utils.unregister_class(IMP_OP_GoogleMapsCapture)
    bpy.utils.unregister_class(MMI_OT_MessagePopup)
